"""Automation Registry — CRUD for automations (repo + service)."""

from __future__ import annotations

from typing import Any, Optional

from backend.core.context import RequestContext
from backend.core.errors import NotFoundError, ValidationError
from backend.core.ids import new_id
from backend.execution_os.automation.models import (
    Automation,
    AutomationStep,
    TriggerKind,
    TriggerSpec,
)
from backend.execution_os.automation.templates import AUTOMATION_TEMPLATES
from backend.repositories.base import TenantScopedRepository
from backend.security.permissions import Permission
from backend.services.event_service import EventService
from backend.services.permission_service import PermissionService


class InMemoryAutomationRepository(TenantScopedRepository[Automation]):
    collection_name = "automations"
    workspace_scoped = True


class AutomationRegistry:
    def __init__(
        self,
        *,
        repository: InMemoryAutomationRepository,
        permissions: PermissionService,
        events: EventService,
    ) -> None:
        self._repo = repository
        self._permissions = permissions
        self._events = events

    def create(
        self,
        ctx: RequestContext,
        *,
        name: str,
        trigger: TriggerSpec,
        steps: list[AutomationStep],
        condition: Optional[dict[str, Any]] = None,
        description: str = "",
        template_key: Optional[str] = None,
    ) -> Automation:
        self._permissions.require(ctx, Permission.MANAGE_AUTOMATIONS.value)
        if not steps:
            raise ValidationError("an automation needs at least one step")
        automation = Automation(
            id=new_id("auto"), name=name, description=description, trigger=trigger,
            condition=condition, steps=steps, template_key=template_key,
        )
        return self._repo.create(automation, ctx)

    def create_from_template(self, ctx: RequestContext, template_key: str) -> Automation:
        spec = AUTOMATION_TEMPLATES.get(template_key)
        if not spec:
            raise NotFoundError(f"unknown automation template '{template_key}'")
        trigger_data = spec["trigger"]
        trigger = TriggerSpec(
            kind=TriggerKind(trigger_data["kind"]),
            event_type=trigger_data.get("event_type"),
            cron=trigger_data.get("cron"),
            interval_seconds=trigger_data.get("interval_seconds"),
        )
        steps = [
            AutomationStep(
                execution_type=s["execution_type"], inputs=s.get("inputs", {}),
                requires_approval=s.get("requires_approval", False),
                depends_on_previous=s.get("depends_on_previous", True),
            )
            for s in spec["steps"]
        ]
        return self.create(
            ctx, name=spec["name"], trigger=trigger, steps=steps,
            condition=spec.get("condition"), description=spec.get("description", ""),
            template_key=template_key,
        )

    def get(self, ctx: RequestContext, automation_id: str) -> Automation:
        automation = self._repo.find_by_id(automation_id, ctx)
        if not automation:
            raise NotFoundError(f"automation {automation_id} not found")
        return automation

    def list(self, ctx: RequestContext) -> list[Automation]:
        return self._repo.list(ctx)

    def set_enabled(self, ctx: RequestContext, automation_id: str, enabled: bool) -> Automation:
        self._permissions.require(ctx, Permission.MANAGE_AUTOMATIONS.value)
        automation = self.get(ctx, automation_id)
        automation.enabled = enabled
        return self._repo.save(automation, ctx)

    def list_for_event(self, ctx: RequestContext, event_type: str) -> list[Automation]:
        return self._repo.list(
            ctx,
            predicate=lambda a: a.enabled
            and a.trigger.kind == TriggerKind.EVENT
            and a.trigger.event_type == event_type,
        )

    def record_run(self, ctx: RequestContext, automation: Automation) -> None:
        automation.run_count += 1
        self._repo.save(automation, ctx)
