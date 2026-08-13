"""Handler registry — "everything is an execution".

Each `execution_type` maps to a handler that performs the actual work by calling
the right subsystem: an AI execution goes to the Phase 4 control plane, a CRM
update goes to a Phase 2 domain service, a notification goes to the Notification
Center, an import creates records. The Execution Manager owns the lifecycle; the
handler owns the doing. New execution types are added by registering a handler —
no manager changes.

Handlers are pure w.r.t. lifecycle: they receive the execution + context, do the
work, and return a `HandlerOutcome` (result payload + cost + optional references).
They never mutate execution status — that's the manager's job.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Optional

from backend.core.context import RequestContext
from backend.core.errors import NotFoundError
from backend.core.logging import get_logger
from backend.execution_os.models import BusinessExecution

logger = get_logger("ambr.execution_os.handlers")

Handler = Callable[[RequestContext, BusinessExecution], "HandlerOutcome"]


@dataclass
class HandlerOutcome:
    result: dict[str, Any] = field(default_factory=dict)
    cost_usd: float = 0.0
    ai_execution_id: Optional[str] = None
    workflow_reference: Optional[str] = None


class HandlerRegistry:
    def __init__(self) -> None:
        self._handlers: dict[str, Handler] = {}

    def register(self, execution_type: str, handler: Handler) -> None:
        self._handlers[execution_type] = handler

    def has(self, execution_type: str) -> bool:
        return execution_type in self._handlers

    def get(self, execution_type: str) -> Handler:
        handler = self._handlers.get(execution_type)
        if handler is None:
            raise NotFoundError(f"no handler registered for execution_type '{execution_type}'")
        return handler

    def types(self) -> list[str]:
        return sorted(self._handlers)


def register_default_handlers(
    registry: HandlerRegistry,
    *,
    ai=None,            # ControlPlaneSDK (Phase 4)
    domains=None,       # DomainSDK (Phase 2)
    notifications=None, # NotificationCenter (Phase 5)
) -> None:
    """Register AMBR's built-in execution handlers. Injected services are optional
    so the OS still boots (with fewer handlers) in a stripped-down configuration."""

    def generic(ctx: RequestContext, ex: BusinessExecution) -> HandlerOutcome:
        return HandlerOutcome(result={"echo": ex.inputs, "type": ex.execution_type})

    registry.register("generic", generic)
    registry.register("noop", generic)

    if ai is not None:
        def ai_agent(ctx: RequestContext, ex: BusinessExecution) -> HandlerOutcome:
            agent_name = ex.inputs.get("agent_name")
            if not agent_name:
                raise NotFoundError("ai.agent execution requires inputs.agent_name")
            associations = ex.inputs.get("associations") or {}
            if ex.entity_type and ex.entity_id and "lead_id" not in associations:
                associations = {**associations, f"{ex.entity_type}_id": ex.entity_id}
            ai_exec = ai.executions.start(
                ctx, agent_name=agent_name, inputs=ex.inputs.get("agent_inputs", {}),
                associations=associations, expected_output=ex.inputs.get("expected_output", {}),
                action=ex.inputs.get("action"),
            )
            return HandlerOutcome(
                result={"ai_status": ai_exec.status.value, "quality": ai_exec.quality.validation_status},
                cost_usd=ai_exec.cost.total_usd, ai_execution_id=ai_exec.id,
                workflow_reference=ai_exec.workflow_id,
            )

        registry.register("ai.agent", ai_agent)

    if domains is not None:
        def crm_update_lead(ctx: RequestContext, ex: BusinessExecution) -> HandlerOutcome:
            changes = ex.inputs.get("changes", {})

            def _apply(lead):
                for k, v in changes.items():
                    setattr(lead, k, v)

            updated = domains.leads.update(ctx, ex.entity_id, _apply)
            return HandlerOutcome(result={"lead_id": updated.id, "version": updated.version})

        def lead_import(ctx: RequestContext, ex: BusinessExecution) -> HandlerOutcome:
            created = []
            for row in ex.inputs.get("leads", []):
                lead = domains.leads.create_lead(ctx, **row)
                created.append(lead.id)
            return HandlerOutcome(result={"imported": len(created), "lead_ids": created})

        registry.register("crm.update_lead", crm_update_lead)
        registry.register("lead.import", lead_import)

    if notifications is not None:
        def notification_send(ctx: RequestContext, ex: BusinessExecution) -> HandlerOutcome:
            n = notifications.send(
                ctx,
                user_id=ex.inputs.get("user_id") or (ctx.actor.id if ctx.actor else ""),
                title=ex.inputs.get("title", "Notification"),
                body=ex.inputs.get("body", ""),
                channels=ex.inputs.get("channels"),
                notification_type=ex.inputs.get("notification_type", "generic"),
            )
            return HandlerOutcome(result={"notification_id": n.id})

        registry.register("notification.send", notification_send)
