"""Execution Manager (Part 1) — the lifecycle authority of the Execution OS.

Owns create → queue → validate → run → pause/resume → retry → complete → recover
→ archive for every business execution. It coordinates the priority, dependency,
resource, retry, approval, human-task, history, snapshot, and notification
subsystems, then dispatches the actual work to the type's handler.

Design notes:
* Optimistic locking on every transition (`save_versioned`) so concurrent
  lifecycle changes can't clobber each other.
* Idempotent create via an optional `idempotency_key`.
* Append-only history + snapshots at key boundaries → event-sourcing friendly.
* Resume/cancel of paused executions is event-driven: the manager subscribes to
  `approval.completed/rejected` and `human_task.completed` and acts under a
  system principal (the OS coordinating an already-authorized action).
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Optional

from backend.core.context import Actor, RequestContext
from backend.core.errors import NotFoundError
from backend.core.ids import new_id, new_request_id
from backend.core.logging import get_logger
from backend.execution_os.approvals.approval_center import ApprovalCenter, ApprovalStep
from backend.execution_os.dependencies.dependency_engine import DependencyEngine
from backend.execution_os.events import ExecutionOSEvents
from backend.execution_os.history.history import ExecutionHistory
from backend.execution_os.history.snapshots import SnapshotStore
from backend.execution_os.lifecycle import EXECUTION_STATE_MACHINE
from backend.execution_os.manager.handlers import HandlerRegistry
from backend.execution_os.models import (
    BusinessExecution,
    ExecutionPriority,
    ExecutionStatus,
    TriggerType,
)
from backend.execution_os.notifications.notification_center import NotificationCenter
from backend.execution_os.priority.priority_engine import PriorityEngine
from backend.execution_os.queue.queue_service import QueueService
from backend.execution_os.repository import InMemoryExecutionOSRepository
from backend.execution_os.retry.retry_manager import RetryManager
from backend.execution_os.scheduler.resource_scheduler import ResourceScheduler
from backend.security.permissions import ALL_PERMISSIONS, Permission
from backend.services.audit_service import AuditService
from backend.services.event_service import EventService
from backend.services.permission_service import PermissionService

logger = get_logger("ambr.execution_os.manager")

# Status → lifecycle event.
_STATUS_EVENT = {
    ExecutionStatus.QUEUED: ExecutionOSEvents.EXECUTION_QUEUED,
    ExecutionStatus.BLOCKED: ExecutionOSEvents.EXECUTION_BLOCKED,
    ExecutionStatus.WAITING_APPROVAL: ExecutionOSEvents.EXECUTION_WAITING_APPROVAL,
    ExecutionStatus.RUNNING: ExecutionOSEvents.EXECUTION_STARTED,
    ExecutionStatus.PAUSED: ExecutionOSEvents.EXECUTION_PAUSED,
    ExecutionStatus.RETRYING: ExecutionOSEvents.EXECUTION_RETRYING,
    ExecutionStatus.COMPLETED: ExecutionOSEvents.EXECUTION_COMPLETED,
    ExecutionStatus.FAILED: ExecutionOSEvents.EXECUTION_FAILED,
    ExecutionStatus.CANCELLED: ExecutionOSEvents.EXECUTION_CANCELLED,
    ExecutionStatus.ARCHIVED: ExecutionOSEvents.EXECUTION_ARCHIVED,
}


class ExecutionManager:
    def __init__(
        self,
        *,
        repository: InMemoryExecutionOSRepository,
        handlers: HandlerRegistry,
        queue: QueueService,
        priority: PriorityEngine,
        dependencies: DependencyEngine,
        resources: ResourceScheduler,
        retry: RetryManager,
        approvals: ApprovalCenter,
        history: ExecutionHistory,
        snapshots: SnapshotStore,
        notifications: NotificationCenter,
        permissions: PermissionService,
        events: EventService,
        audit: AuditService,
    ) -> None:
        self._repo = repository
        self._handlers = handlers
        self._queue = queue
        self._priority = priority
        self._dependencies = dependencies
        self._resources = resources
        self._retry = retry
        self._approvals = approvals
        self._history = history
        self._snapshots = snapshots
        self._notifications = notifications
        self._permissions = permissions
        self._events = events
        self._audit = audit

    # --- create ---------------------------------------------------------------

    def create(
        self,
        ctx: RequestContext,
        *,
        execution_type: str,
        entity_type: Optional[str] = None,
        entity_id: Optional[str] = None,
        inputs: Optional[dict[str, Any]] = None,
        priority: ExecutionPriority = ExecutionPriority.NORMAL,
        trigger: TriggerType = TriggerType.MANUAL,
        depends_on: Optional[list[str]] = None,
        requires_approval: bool = False,
        approval_steps: Optional[list[ApprovalStep]] = None,
        scheduled_for: Optional[datetime] = None,
        idempotency_key: Optional[str] = None,
        priority_signals: Optional[dict[str, Any]] = None,
        automation_id: Optional[str] = None,
        session_id: Optional[str] = None,
    ) -> BusinessExecution:
        self._permissions.require(ctx, Permission.CREATE_EXECUTIONS.value)

        # Idempotency: return the existing execution for a repeated key.
        if idempotency_key:
            existing = self._repo.find_by_idempotency_key(ctx, idempotency_key)
            if existing:
                return existing

        execution = BusinessExecution(
            id=new_id("bexec"), execution_type=execution_type, entity_type=entity_type,
            entity_id=entity_id, inputs=inputs or {}, priority=priority, trigger=trigger,
            depends_on=depends_on or [], scheduled_for=scheduled_for, idempotency_key=idempotency_key,
            automation_id=automation_id, session_id=session_id or ctx.session_id,
            queue=self._queue.route(execution_type),
        )
        execution.priority_score = self._priority.score(execution, signals=priority_signals)
        execution = self._repo.create(execution, ctx)

        self._history.record(ctx, execution_id=execution.id, kind="input", data={"execution_type": execution_type, "inputs": execution.inputs})
        self._events.publish(ctx, ExecutionOSEvents.EXECUTION_CREATED, {"id": execution.id, "execution_type": execution_type})
        self._audit.record(ctx, action="execution.created", target_type="execution", target_id=execution.id, new_value={"type": execution_type})

        # Route to the correct initial state.
        if requires_approval:
            req = self._approvals.request(
                ctx, execution_id=execution.id, action=execution_type,
                steps=approval_steps,
            )
            execution.approval_reference = req.id
            self._snapshots.capture(ctx, execution, label="before_approval")
            return self._transition(ctx, execution, ExecutionStatus.WAITING_APPROVAL)

        dep_state = self._dependencies.evaluate(ctx, execution)
        if not dep_state.ready:
            return self._transition(ctx, execution, ExecutionStatus.BLOCKED, extra={"pending": dep_state.pending})

        execution = self._transition(ctx, execution, ExecutionStatus.QUEUED)
        return self._try_dispatch(ctx, execution)

    # --- dispatch + run -------------------------------------------------------

    def _try_dispatch(self, ctx: RequestContext, execution: BusinessExecution) -> BusinessExecution:
        # Respect a future schedule and resource throttling.
        if execution.scheduled_for and execution.scheduled_for > datetime.now(timezone.utc):
            return execution
        if not self._resources.can_admit(ctx):
            return execution  # stays QUEUED; a later tick / release will pick it up
        return self._run(ctx, execution)

    def _run(self, ctx: RequestContext, execution: BusinessExecution) -> BusinessExecution:
        self._resources.acquire(ctx, execution.queue)
        started = datetime.now(timezone.utc)
        try:
            execution = self._transition(ctx, execution, ExecutionStatus.RUNNING)
            handler = self._handlers.get(execution.execution_type)
            outcome = handler(ctx, execution)

            execution.result = outcome.result
            execution.execution_cost_usd = outcome.cost_usd
            execution.ai_execution_id = outcome.ai_execution_id
            execution.workflow_reference = outcome.workflow_reference
            execution.progress = 1.0
            execution.execution_time_ms = int((datetime.now(timezone.utc) - started).total_seconds() * 1000)

            self._history.record(ctx, execution_id=execution.id, kind="output", data={"result": outcome.result, "cost_usd": outcome.cost_usd})
            completed = self._transition(ctx, execution, ExecutionStatus.COMPLETED)
            self._snapshots.capture(ctx, completed, label="final")
            self._unblock_dependents(ctx, completed.id)
            return completed
        except Exception as exc:  # noqa: BLE001 - failures are a normal lifecycle outcome
            logger.warning("execution %s handler failed: %s", execution.id, exc)
            execution.error = str(exc)
            self._history.record(ctx, execution_id=execution.id, kind="error", data={"error": str(exc)})
            return self._handle_failure(ctx, execution)
        finally:
            self._resources.release(ctx, execution.queue)

    def _handle_failure(self, ctx: RequestContext, execution: BusinessExecution) -> BusinessExecution:
        if self._retry.should_retry(execution):
            execution.retry_count += 1
            execution = self._transition(ctx, execution, ExecutionStatus.RETRYING)
            execution = self._transition(ctx, execution, ExecutionStatus.QUEUED, extra={"retry": execution.retry_count})
            return self._try_dispatch(ctx, execution)
        failed = self._transition(ctx, execution, ExecutionStatus.FAILED)
        if failed.created_by:
            self._notifications.send(
                ctx, user_id=failed.created_by, title="Execution failed",
                body=f"{failed.execution_type} failed: {failed.error}",
                notification_type="execution.failed", level="error",
                data={"execution_id": failed.id},
            )
        return failed

    def _unblock_dependents(self, ctx: RequestContext, execution_id: str) -> None:
        for dependent in self._dependencies.dependents_of(ctx, execution_id):
            if dependent.status != ExecutionStatus.BLOCKED:
                continue
            state = self._dependencies.evaluate(ctx, dependent)
            if state.ready:
                unblocked = self._transition(ctx, dependent, ExecutionStatus.QUEUED)
                self._try_dispatch(ctx, unblocked)
            elif state.blocked:
                self._transition(ctx, dependent, ExecutionStatus.CANCELLED, extra={"reason": "dependency failed"})

    # --- lifecycle controls ---------------------------------------------------

    def get(self, ctx: RequestContext, execution_id: str) -> BusinessExecution:
        self._permissions.require(ctx, Permission.VIEW_EXECUTIONS.value)
        execution = self._repo.find_by_id(execution_id, ctx)
        if not execution:
            raise NotFoundError(f"execution {execution_id} not found")
        return execution

    def list(self, ctx: RequestContext, *, status: Optional[ExecutionStatus] = None) -> list[BusinessExecution]:
        self._permissions.require(ctx, Permission.VIEW_EXECUTIONS.value)
        return self._repo.list_by_status(ctx, status) if status else self._repo.list(ctx)

    def list_active(self, ctx: RequestContext) -> list[BusinessExecution]:
        self._permissions.require(ctx, Permission.VIEW_EXECUTIONS.value)
        return self._repo.list_active(ctx)

    def pause(self, ctx: RequestContext, execution_id: str) -> BusinessExecution:
        self._permissions.require(ctx, Permission.MANAGE_EXECUTIONS.value)
        return self._transition(ctx, self.get(ctx, execution_id), ExecutionStatus.PAUSED)

    def resume(self, ctx: RequestContext, execution_id: str) -> BusinessExecution:
        self._permissions.require(ctx, Permission.MANAGE_EXECUTIONS.value)
        execution = self.get(ctx, execution_id)
        execution = self._transition(ctx, execution, ExecutionStatus.QUEUED)
        self._events.publish(ctx, ExecutionOSEvents.EXECUTION_RESUMED, {"id": execution_id})
        return self._try_dispatch(ctx, execution)

    def cancel(self, ctx: RequestContext, execution_id: str) -> BusinessExecution:
        self._permissions.require(ctx, Permission.MANAGE_EXECUTIONS.value)
        return self._transition(ctx, self.get(ctx, execution_id), ExecutionStatus.CANCELLED)

    def retry(self, ctx: RequestContext, execution_id: str) -> BusinessExecution:
        self._permissions.require(ctx, Permission.MANAGE_EXECUTIONS.value)
        execution = self.get(ctx, execution_id)
        execution.retry_count += 1
        execution = self._transition(ctx, execution, ExecutionStatus.RETRYING)
        execution = self._transition(ctx, execution, ExecutionStatus.QUEUED, extra={"manual_retry": True})
        return self._try_dispatch(ctx, execution)

    def archive(self, ctx: RequestContext, execution_id: str) -> BusinessExecution:
        self._permissions.require(ctx, Permission.MANAGE_EXECUTIONS.value)
        return self._transition(ctx, self.get(ctx, execution_id), ExecutionStatus.ARCHIVED)

    # --- event-driven resume (approvals / human tasks) -----------------------

    def bind_events(self) -> None:
        self._events.subscribe(ExecutionOSEvents.APPROVAL_COMPLETED, self._on_approval_completed)
        self._events.subscribe(ExecutionOSEvents.APPROVAL_REJECTED, self._on_approval_rejected)
        self._events.subscribe(ExecutionOSEvents.HUMAN_TASK_COMPLETED, self._on_human_task_completed)

    def _on_approval_completed(self, event) -> None:
        self._resume_from_event(event, approved=True)

    def _on_approval_rejected(self, event) -> None:
        self._resume_from_event(event, approved=False)

    def _on_human_task_completed(self, event) -> None:
        # A completed human task resumes its execution (decision recorded on the task).
        self._resume_from_event(event, approved=event.payload.get("decision") != "reject")

    def _resume_from_event(self, event, *, approved: bool) -> None:
        execution_id = event.payload.get("execution_id")
        if not execution_id or not event.tenant_id or not event.workspace_id:
            return
        sctx = self._system_ctx(event)
        execution = self._repo.find_by_id(execution_id, sctx)
        if not execution or execution.status != ExecutionStatus.WAITING_APPROVAL:
            return
        if approved:
            self._snapshots.capture(sctx, execution, label="after_approval")
            execution = self._transition(sctx, execution, ExecutionStatus.QUEUED)
            self._try_dispatch(sctx, execution)
        else:
            self._transition(sctx, execution, ExecutionStatus.CANCELLED, extra={"reason": "approval_rejected"})

    def _system_ctx(self, event) -> RequestContext:
        """A system principal for internal coordination of an already-authorized
        action. Scoped to the event's tenant/workspace; broad permissions because
        the OS is resuming work a human already approved."""
        return (
            RequestContext.anonymous(new_request_id())
            .with_actor(
                Actor(id="system", type="service", display_name="execution-os"),
                tenant_id=event.tenant_id,
                permissions=frozenset(ALL_PERMISSIONS),
            )
            .with_workspace(event.workspace_id)
        )

    # --- recovery -------------------------------------------------------------

    def recover_workspace(self, ctx: RequestContext, *, dispatch: bool = True) -> list[BusinessExecution]:
        """Re-queue executions left RUNNING (e.g. after a crash) and re-dispatch."""
        self._permissions.require(ctx, Permission.MANAGE_EXECUTIONS.value)
        recovered: list[BusinessExecution] = []
        for execution in self._repo.list_by_status(ctx, ExecutionStatus.RUNNING):
            execution = self._transition(ctx, execution, ExecutionStatus.QUEUED, extra={"recovered": True})
            self._events.publish(ctx, ExecutionOSEvents.EXECUTION_RECOVERED, {"id": execution.id})
            self._history.record(ctx, execution_id=execution.id, kind="event", data={"recovered": True})
            if dispatch:
                execution = self._try_dispatch(ctx, execution)
            recovered.append(execution)
        return recovered

    # --- internal transition --------------------------------------------------

    def _transition(
        self,
        ctx: RequestContext,
        execution: BusinessExecution,
        target: ExecutionStatus,
        *,
        extra: Optional[dict[str, Any]] = None,
    ) -> BusinessExecution:
        source = execution.status
        EXECUTION_STATE_MACHINE.validate_transition(
            entity=execution, source=source.value, target=target.value, ctx=ctx,
            has_permission=lambda _p: True,
        )
        execution.status = target
        now = datetime.now(timezone.utc)
        if target == ExecutionStatus.RUNNING and execution.started_at is None:
            execution.started_at = now
        if target in (ExecutionStatus.COMPLETED, ExecutionStatus.FAILED, ExecutionStatus.CANCELLED):
            execution.completed_at = now

        expected = execution.version
        execution.bump_version()
        saved = self._repo.save_versioned(execution, ctx, expected_version=expected)

        self._history.record(ctx, execution_id=saved.id, kind="status_change", data={"from": source.value, "to": target.value, **(extra or {})})
        event = _STATUS_EVENT.get(target)
        if event:
            self._events.publish(ctx, event, {"id": saved.id, "from": source.value, "to": target.value, **(extra or {})})
        return saved
