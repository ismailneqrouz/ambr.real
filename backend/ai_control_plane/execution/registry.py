"""Execution Registry — the record and lifecycle authority (Parts 8, 9).

Owns creation, storage, and *legal* state transitions of every execution. The
gateway orchestrates the pipeline and calls the registry to persist state; the
registry validates each transition against the execution state machine and
publishes the matching event. Permission checks happen at the gateway/API edge.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

from backend.ai_control_plane.events import ControlPlaneEvents
from backend.ai_control_plane.execution.lifecycle import EXECUTION_STATE_MACHINE
from backend.ai_control_plane.execution.models import Execution, ExecutionStatus
from backend.ai_control_plane.execution.repository import InMemoryExecutionRepository
from backend.core.context import RequestContext
from backend.core.errors import NotFoundError
from backend.security.permissions import Permission
from backend.services.audit_service import AuditService
from backend.services.event_service import EventService
from backend.services.permission_service import PermissionService

# Which event to publish when an execution enters a given status.
_STATUS_EVENT = {
    ExecutionStatus.CREATED: ControlPlaneEvents.EXECUTION_CREATED,
    ExecutionStatus.QUEUED: ControlPlaneEvents.EXECUTION_QUEUED,
    ExecutionStatus.RUNNING: ControlPlaneEvents.EXECUTION_STARTED,
    ExecutionStatus.PAUSED: ControlPlaneEvents.EXECUTION_PAUSED,
    ExecutionStatus.COMPLETED: ControlPlaneEvents.EXECUTION_COMPLETED,
    ExecutionStatus.FAILED: ControlPlaneEvents.EXECUTION_FAILED,
    ExecutionStatus.CANCELLED: ControlPlaneEvents.EXECUTION_CANCELLED,
    ExecutionStatus.TIMEOUT: ControlPlaneEvents.EXECUTION_TIMEOUT,
}


class ExecutionRegistry:
    def __init__(
        self,
        *,
        repository: InMemoryExecutionRepository,
        permissions: PermissionService,
        events: EventService,
        audit: AuditService,
    ) -> None:
        self._repo = repository
        self._permissions = permissions
        self._events = events
        self._audit = audit

    def create(self, ctx: RequestContext, execution: Execution) -> Execution:
        execution.status = ExecutionStatus.CREATED
        created = self._repo.create(execution, ctx)
        self._events.publish(ctx, ControlPlaneEvents.EXECUTION_CREATED, {"execution_id": created.id})
        self._audit.record(
            ctx, action="ai.execution.created", target_type="execution", target_id=created.id,
            new_value={"agent": created.agent_name},
        )
        return created

    def get(self, ctx: RequestContext, execution_id: str) -> Execution:
        self._permissions.require(ctx, Permission.VIEW_EXECUTIONS.value)
        execution = self._repo.find_by_id(execution_id, ctx)
        if not execution:
            raise NotFoundError(f"execution {execution_id} not found")
        return execution

    def _get_internal(self, ctx: RequestContext, execution_id: str) -> Execution:
        execution = self._repo.find_by_id(execution_id, ctx)
        if not execution:
            raise NotFoundError(f"execution {execution_id} not found")
        return execution

    def list(self, ctx: RequestContext, *, status: Optional[ExecutionStatus] = None) -> list[Execution]:
        self._permissions.require(ctx, Permission.VIEW_EXECUTIONS.value)
        if status:
            return self._repo.list_by_status(ctx, status)
        return self._repo.list(ctx)

    def list_active(self, ctx: RequestContext) -> list[Execution]:
        self._permissions.require(ctx, Permission.VIEW_EXECUTIONS.value)
        return self._repo.list_active(ctx)

    def save(self, ctx: RequestContext, execution: Execution) -> Execution:
        return self._repo.save(execution, ctx)

    def transition(
        self,
        ctx: RequestContext,
        execution: Execution,
        target: ExecutionStatus,
        *,
        reason: str = "",
    ) -> Execution:
        """Validate and apply a lifecycle transition, publishing the matching event."""
        source = execution.status
        EXECUTION_STATE_MACHINE.validate_transition(
            entity=execution,
            source=source.value,
            target=target.value,
            ctx=ctx,
            has_permission=lambda _perm: True,  # authorization handled upstream
        )
        execution.status = target
        now = datetime.now(timezone.utc)
        if target == ExecutionStatus.RUNNING and execution.started_at is None:
            execution.started_at = now
        if target in (ExecutionStatus.COMPLETED, ExecutionStatus.FAILED,
                      ExecutionStatus.CANCELLED, ExecutionStatus.TIMEOUT):
            execution.finished_at = now
            if execution.started_at:
                execution.duration_ms = int((now - execution.started_at).total_seconds() * 1000)
        saved = self._repo.save(execution, ctx)

        event = _STATUS_EVENT.get(target)
        if event:
            self._events.publish(
                ctx, event,
                {"execution_id": saved.id, "from": source.value, "to": target.value, "reason": reason},
            )
        return saved
