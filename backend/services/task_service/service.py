"""Task service — controller for tasks."""

from __future__ import annotations

from typing import Any

from backend.core.context import RequestContext
from backend.core.ids import new_id
from backend.domain.base_service import DomainConfig, DomainService
from backend.domain.relationships import RelationshipEngine
from backend.security.permissions import Permission
from backend.services.audit_service import AuditService
from backend.services.event_service import EventService
from backend.services.permission_service import PermissionService
from backend.services.task_service.events import TaskEvents
from backend.services.task_service.lifecycle import TASK_STATE_MACHINE
from backend.services.task_service.models import Task, TaskStatus
from backend.services.task_service.repository import InMemoryTaskRepository
from backend.services.task_service.validators import validate_task
from backend.services.timeline_service.service import TimelineService

_CONFIG = DomainConfig(
    entity_type="task",
    state_machine=TASK_STATE_MACHINE,
    perm_view=Permission.VIEW_TASKS.value,
    perm_edit=Permission.EDIT_TASKS.value,
    perm_delete=Permission.EDIT_TASKS.value,
    event_created=TaskEvents.CREATED,
    event_updated=TaskEvents.UPDATED,
    event_state_changed=TaskEvents.STATE_CHANGED,
    event_deleted=TaskEvents.DELETED,
)


class TaskService(DomainService[Task]):
    def __init__(
        self,
        *,
        repository: InMemoryTaskRepository,
        permissions: PermissionService,
        events: EventService,
        audit: AuditService,
        timeline: TimelineService,
        relationships: RelationshipEngine,
    ) -> None:
        super().__init__(
            config=_CONFIG, repository=repository, permissions=permissions,
            events=events, audit=audit, timeline=timeline,
        )
        self._relationships = relationships

    def create_task(self, ctx: RequestContext, **fields: Any) -> Task:
        if fields.get("owner") is None:
            fields["owner"] = ctx.actor.id if ctx.actor else None
        task = Task(id=new_id("task"), **fields)
        validate_task(task)
        created = self.create(ctx, task)
        if created.related_type and created.related_id:
            self._relationships.relate(
                ctx, from_type=created.related_type, from_id=created.related_id,
                to_type="task", to_id=created.id, kind="has_task",
            )
        return created

    def complete(self, ctx: RequestContext, task_id: str) -> Task:
        task = self.change_state(ctx, task_id, TaskStatus.COMPLETED, reason="completed")
        self._events.publish(ctx, TaskEvents.COMPLETED, {"id": task_id})
        return task

    def list_for(self, ctx: RequestContext, related_type: str, related_id: str) -> list[Task]:
        return self.list(
            ctx, predicate=lambda t: t.related_type == related_type and t.related_id == related_id
        )
