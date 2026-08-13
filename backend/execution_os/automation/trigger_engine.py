"""Trigger Engine (Part 5).

Matches events to event-triggered automations. It subscribes to the bus and, for
each domain event, runs the automations in that event's workspace whose trigger
matches. Facts for rule evaluation are the event payload enriched with the
triggering entity's fields (via an injected resolver), so rules can reference
`lead_score`, `stage`, etc.

Safety: events emitted under the `system` principal (i.e. produced by executions
the OS itself ran) are ignored, so automation-induced domain changes cannot
re-trigger automations in an unbounded cascade. Explicit chaining is via steps.
"""

from __future__ import annotations

from typing import Any, Callable, Optional

from backend.core.context import Actor, RequestContext
from backend.core.ids import new_request_id
from backend.core.logging import get_logger
from backend.execution_os.automation.automation_engine import AutomationEngine
from backend.execution_os.automation.registry import AutomationRegistry
from backend.events.bus import EventBus
from backend.models import Event
from backend.security.permissions import ALL_PERMISSIONS

logger = get_logger("ambr.execution_os.trigger")

# Resolver: (ctx, entity_type, entity_id) -> summary dict | None.
EntityResolver = Callable[[RequestContext, str, str], Optional[dict[str, Any]]]


class TriggerEngine:
    def __init__(
        self,
        *,
        registry: AutomationRegistry,
        engine: AutomationEngine,
        entity_resolver: Optional[EntityResolver] = None,
    ) -> None:
        self._registry = registry
        self._engine = engine
        self._resolve_entity = entity_resolver

    def attach_to_bus(self, bus: EventBus) -> None:
        bus.subscribe("*", self._on_event)

    def _on_event(self, event: Event) -> None:
        # Only domain events can trigger; ignore execution-os/automation internals
        # and anything the system principal produced (prevents cascades).
        if event.event_type.startswith(("execution.", "automation.", "approval.", "notification.", "human_task.", "ai.", "context.")):
            return
        if event.actor == "system":
            return
        if not event.tenant_id or not event.workspace_id:
            return

        sctx = self._system_ctx(event)
        automations = self._registry.list_for_event(sctx, event.event_type)
        if not automations:
            return

        facts = dict(event.payload)
        entity_type = event.payload.get("entity_type")
        entity_id = event.payload.get("id")
        if self._resolve_entity and entity_type and entity_id:
            summary = self._resolve_entity(sctx, entity_type, entity_id)
            if summary:
                facts = {**summary, **facts}

        for automation in automations:
            try:
                self._engine.run(sctx, automation, facts=facts)
            except Exception:  # noqa: BLE001 - one bad automation must not break others
                logger.exception("automation %s failed on event %s", automation.id, event.event_type)

    def _system_ctx(self, event: Event) -> RequestContext:
        return (
            RequestContext.anonymous(new_request_id())
            .with_actor(
                Actor(id="system", type="service", display_name="trigger-engine"),
                tenant_id=event.tenant_id,
                permissions=frozenset(ALL_PERMISSIONS),
            )
            .with_workspace(event.workspace_id)
        )
