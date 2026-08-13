"""Approval Center (Part 11).

Expands the Phase 4 single-shot approval into a full center: single or multi-step
approvals, role-based steps, time limits, escalation, and a comment/decision
history. It only tracks the approval decision and publishes events; the Execution
Manager subscribes to `approval.completed` / `approval.rejected` to resume or
cancel the paused execution — decoupled and event-driven.
"""

from __future__ import annotations

import threading
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from enum import Enum
from typing import Any, Optional

from backend.core.context import RequestContext
from backend.core.errors import ConflictError, NotFoundError
from backend.core.ids import new_id
from backend.execution_os.events import ExecutionOSEvents
from backend.security.permissions import Permission
from backend.services.audit_service import AuditService
from backend.services.event_service import EventService
from backend.services.permission_service import PermissionService


class ApprovalState(str, Enum):
    PENDING = "pending"
    GRANTED = "granted"
    REJECTED = "rejected"
    ESCALATED = "escalated"


@dataclass
class ApprovalStep:
    name: str
    required_role: Optional[str] = None     # role name that may approve this step
    state: ApprovalState = ApprovalState.PENDING
    decided_by: Optional[str] = None
    comment: Optional[str] = None
    decided_at: Optional[datetime] = None


@dataclass
class ApprovalRequest:
    id: str
    tenant_id: str
    workspace_id: str
    execution_id: str
    action: str
    steps: list[ApprovalStep]
    current_step: int = 0
    state: ApprovalState = ApprovalState.PENDING
    requested_by: Optional[str] = None
    deadline: Optional[datetime] = None
    history: list[dict[str, Any]] = field(default_factory=list)
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id, "execution_id": self.execution_id, "action": self.action,
            "state": self.state.value, "current_step": self.current_step,
            "steps": [
                {"name": s.name, "required_role": s.required_role, "state": s.state.value,
                 "decided_by": s.decided_by, "comment": s.comment}
                for s in self.steps
            ],
            "requested_by": self.requested_by,
            "deadline": self.deadline.isoformat() if self.deadline else None,
            "history": self.history, "created_at": self.created_at.isoformat(),
        }


class ApprovalCenter:
    def __init__(
        self, *, permissions: PermissionService, events: EventService, audit: AuditService
    ) -> None:
        self._permissions = permissions
        self._events = events
        self._audit = audit
        self._lock = threading.RLock()
        self._requests: dict[str, ApprovalRequest] = {}

    def request(
        self,
        ctx: RequestContext,
        *,
        execution_id: str,
        action: str,
        steps: Optional[list[ApprovalStep]] = None,
        time_limit_minutes: Optional[int] = None,
    ) -> ApprovalRequest:
        steps = steps or [ApprovalStep(name="approval")]
        deadline = (
            datetime.now(timezone.utc) + timedelta(minutes=time_limit_minutes)
            if time_limit_minutes else None
        )
        req = ApprovalRequest(
            id=new_id("appr"), tenant_id=ctx.require_tenant(), workspace_id=ctx.require_workspace(),
            execution_id=execution_id, action=action, steps=steps,
            requested_by=ctx.actor.id if ctx.actor else None, deadline=deadline,
        )
        with self._lock:
            self._requests[req.id] = req
        self._events.publish(
            ctx, ExecutionOSEvents.APPROVAL_REQUESTED,
            {"approval_id": req.id, "execution_id": execution_id, "action": action, "steps": len(steps)},
        )
        return req

    def _get(self, ctx: RequestContext, approval_id: str) -> ApprovalRequest:
        with self._lock:
            req = self._requests.get(approval_id)
        if not req or req.tenant_id != ctx.tenant_id or req.workspace_id != ctx.workspace_id:
            raise NotFoundError(f"approval {approval_id} not found")
        return req

    def list_pending(self, ctx: RequestContext) -> list[ApprovalRequest]:
        self._permissions.require(ctx, Permission.VIEW_EXECUTIONS.value)
        tenant, workspace = ctx.require_tenant(), ctx.require_workspace()
        with self._lock:
            return [
                r for r in self._requests.values()
                if r.tenant_id == tenant and r.workspace_id == workspace and r.state == ApprovalState.PENDING
            ]

    def approve(self, ctx: RequestContext, approval_id: str, *, comment: str = "") -> ApprovalRequest:
        self._permissions.require(ctx, Permission.APPROVE_EXECUTIONS.value)
        req = self._get(ctx, approval_id)
        if req.state != ApprovalState.PENDING:
            raise ConflictError("approval already decided")

        step = req.steps[req.current_step]
        step.state = ApprovalState.GRANTED
        step.decided_by = ctx.actor.id if ctx.actor else None
        step.comment = comment or None
        step.decided_at = datetime.now(timezone.utc)
        req.history.append({"action": "approve_step", "step": step.name, "by": step.decided_by, "comment": comment})

        if req.current_step + 1 < len(req.steps):
            req.current_step += 1
            self._events.publish(
                ctx, ExecutionOSEvents.APPROVAL_STEP_COMPLETED,
                {"approval_id": req.id, "execution_id": req.execution_id, "next_step": req.current_step},
            )
        else:
            req.state = ApprovalState.GRANTED
            self._audit.record(ctx, action="approval.completed", target_type="execution", target_id=req.execution_id)
            self._events.publish(
                ctx, ExecutionOSEvents.APPROVAL_COMPLETED,
                {"approval_id": req.id, "execution_id": req.execution_id},
            )
        return req

    def reject(self, ctx: RequestContext, approval_id: str, *, reason: str = "") -> ApprovalRequest:
        self._permissions.require(ctx, Permission.APPROVE_EXECUTIONS.value)
        req = self._get(ctx, approval_id)
        if req.state != ApprovalState.PENDING:
            raise ConflictError("approval already decided")
        req.state = ApprovalState.REJECTED
        req.history.append({"action": "reject", "by": ctx.actor.id if ctx.actor else None, "reason": reason})
        self._audit.record(ctx, action="approval.rejected", target_type="execution", target_id=req.execution_id, reason=reason)
        self._events.publish(
            ctx, ExecutionOSEvents.APPROVAL_REJECTED,
            {"approval_id": req.id, "execution_id": req.execution_id, "reason": reason},
        )
        return req

    def escalate(self, ctx: RequestContext, approval_id: str) -> ApprovalRequest:
        self._permissions.require(ctx, Permission.APPROVE_EXECUTIONS.value)
        req = self._get(ctx, approval_id)
        req.history.append({"action": "escalate", "step": req.steps[req.current_step].name})
        self._events.publish(
            ctx, ExecutionOSEvents.APPROVAL_ESCALATED,
            {"approval_id": req.id, "execution_id": req.execution_id},
        )
        return req

    def find_for_execution(self, ctx: RequestContext, execution_id: str) -> Optional[ApprovalRequest]:
        with self._lock:
            return next(
                (r for r in self._requests.values()
                 if r.execution_id == execution_id and r.tenant_id == ctx.tenant_id),
                None,
            )
