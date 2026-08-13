"""Automation Engine (Part 3).

Turns an automation into a chain of business executions. It evaluates the
condition (RuleEngine) against the trigger facts; if it passes, it materializes
the steps into executions through the Execution Manager — sequential steps chained
by dependencies, approval-gated steps paused for humans. It decides WHEN/WHAT/WHY;
the Execution Manager + handlers do the running.
"""

from __future__ import annotations

from typing import Any, Optional

from backend.core.context import RequestContext
from backend.core.logging import get_logger
from backend.execution_os.automation.models import Automation
from backend.execution_os.automation.registry import AutomationRegistry
from backend.execution_os.automation.rule_engine import RuleEngine
from backend.execution_os.events import ExecutionOSEvents
from backend.execution_os.manager.execution_manager import ExecutionManager
from backend.execution_os.models import ExecutionPriority, TriggerType
from backend.security.permissions import Permission
from backend.services.event_service import EventService
from backend.services.permission_service import PermissionService

logger = get_logger("ambr.execution_os.automation")


class AutomationEngine:
    def __init__(
        self,
        *,
        manager: ExecutionManager,
        registry: AutomationRegistry,
        rules: RuleEngine,
        permissions: PermissionService,
        events: EventService,
    ) -> None:
        self._manager = manager
        self._registry = registry
        self._rules = rules
        self._permissions = permissions
        self._events = events

    def run(
        self,
        ctx: RequestContext,
        automation: Automation,
        *,
        facts: Optional[dict[str, Any]] = None,
        trigger: TriggerType = TriggerType.AUTOMATION,
    ) -> list[str]:
        """Evaluate the condition and materialize the steps into executions.

        Returns the created execution ids (empty if the condition failed)."""
        facts = facts or {}
        if not self._rules.evaluate(automation.condition, facts):
            return []

        self._events.publish(
            ctx, ExecutionOSEvents.AUTOMATION_TRIGGERED,
            {"automation_id": automation.id, "name": automation.name},
        )

        entity_type = facts.get("entity_type")
        entity_id = facts.get("id") or facts.get("entity_id")
        created_ids: list[str] = []
        previous_id: Optional[str] = None

        for index, step in enumerate(automation.steps):
            depends_on = [previous_id] if (step.depends_on_previous and previous_id) else []
            execution = self._manager.create(
                ctx,
                execution_type=step.execution_type,
                entity_type=entity_type,
                entity_id=entity_id,
                inputs=step.inputs,
                priority=ExecutionPriority.NORMAL,
                trigger=trigger,
                depends_on=depends_on,
                requires_approval=step.requires_approval,
                automation_id=automation.id,
                idempotency_key=f"{automation.id}:{facts.get('id','')}:{index}" if facts.get("id") else None,
            )
            created_ids.append(execution.id)
            previous_id = execution.id

        self._registry.record_run(ctx, automation)
        self._events.publish(
            ctx, ExecutionOSEvents.AUTOMATION_COMPLETED,
            {"automation_id": automation.id, "executions": len(created_ids)},
        )
        return created_ids

    def run_manual(self, ctx: RequestContext, automation_id: str, *, facts: Optional[dict] = None) -> list[str]:
        self._permissions.require(ctx, Permission.RUN_AUTOMATIONS.value)
        automation = self._registry.get(ctx, automation_id)
        return self.run(ctx, automation, facts=facts, trigger=TriggerType.MANUAL)
