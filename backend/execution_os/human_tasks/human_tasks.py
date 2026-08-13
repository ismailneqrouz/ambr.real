"""Human Tasks (Part 12).

Some executions pause for a human — approve an email, review a proposal, verify
CRM data, confirm AI output, assign a sales owner. A `HumanTask` records the ask,
pauses its execution, and on completion publishes `human_task.completed` so the
Execution Manager resumes the paused execution with the human's decision.
"""

from __future__ import annotations

import threading
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Optional

from backend.core.context import RequestContext
from backend.core.errors import ConflictError, NotFoundError
from backend.core.ids import new_id
from backend.execution_os.events import ExecutionOSEvents
from backend.security.permissions import Permission
from backend.services.event_service import EventService
from backend.services.permission_service import PermissionService


class HumanTaskState(str, Enum):
    PENDING = "pending"
    COMPLETED = "completed"


@dataclass
class HumanTask:
    id: str
    tenant_id: str
    workspace_id: str
    execution_id: str
    title: str
    task_type: str                          # "approve_email" | "review_proposal" | ...
    description: str = ""
    assignee: Optional[str] = None
    state: HumanTaskState = HumanTaskState.PENDING
    decision: Optional[str] = None
    comment: Optional[str] = None
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    completed_at: Optional[datetime] = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id, "execution_id": self.execution_id, "title": self.title,
            "task_type": self.task_type, "description": self.description, "assignee": self.assignee,
            "state": self.state.value, "decision": self.decision, "comment": self.comment,
            "created_at": self.created_at.isoformat(),
        }


class HumanTaskService:
    def __init__(self, *, permissions: PermissionService, events: EventService) -> None:
        self._permissions = permissions
        self._events = events
        self._lock = threading.RLock()
        self._tasks: dict[str, HumanTask] = {}

    def create(
        self,
        ctx: RequestContext,
        *,
        execution_id: str,
        title: str,
        task_type: str,
        description: str = "",
        assignee: Optional[str] = None,
    ) -> HumanTask:
        task = HumanTask(
            id=new_id("htask"), tenant_id=ctx.require_tenant(), workspace_id=ctx.require_workspace(),
            execution_id=execution_id, title=title, task_type=task_type, description=description,
            assignee=assignee,
        )
        with self._lock:
            self._tasks[task.id] = task
        self._events.publish(
            ctx, ExecutionOSEvents.HUMAN_TASK_CREATED,
            {"task_id": task.id, "execution_id": execution_id, "task_type": task_type},
        )
        return task

    def list_pending(self, ctx: RequestContext) -> list[HumanTask]:
        self._permissions.require(ctx, Permission.VIEW_EXECUTIONS.value)
        tenant, workspace = ctx.require_tenant(), ctx.require_workspace()
        with self._lock:
            return [
                t for t in self._tasks.values()
                if t.tenant_id == tenant and t.workspace_id == workspace and t.state == HumanTaskState.PENDING
            ]

    def complete(self, ctx: RequestContext, task_id: str, *, decision: str, comment: str = "") -> HumanTask:
        self._permissions.require(ctx, Permission.COMPLETE_HUMAN_TASKS.value)
        with self._lock:
            task = self._tasks.get(task_id)
            if not task or task.tenant_id != ctx.tenant_id:
                raise NotFoundError(f"human task {task_id} not found")
            if task.state != HumanTaskState.PENDING:
                raise ConflictError("human task already completed")
            task.state = HumanTaskState.COMPLETED
            task.decision = decision
            task.comment = comment or None
            task.completed_at = datetime.now(timezone.utc)
        self._events.publish(
            ctx, ExecutionOSEvents.HUMAN_TASK_COMPLETED,
            {"task_id": task_id, "execution_id": task.execution_id, "decision": decision},
        )
        return task
