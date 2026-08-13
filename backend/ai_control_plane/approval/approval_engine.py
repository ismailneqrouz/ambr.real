"""Approval Engine.

Some executions require human approval before dispatch — deleting CRM data,
launching a campaign, sending email/LinkedIn, placing calls, or spending above a
threshold. The engine records pending approvals (tenant/workspace scoped),
publishes an approval-requested event, and resolves grant/reject decisions gated
by the `can_approve_executions` permission.

The engine only tracks the approval decision; the gateway is what pauses the
execution (WAITING) and resumes it on grant.
"""

from __future__ import annotations

import threading
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Optional

from backend.ai_control_plane.events import ControlPlaneEvents
from backend.core.context import RequestContext
from backend.core.errors import ConflictError, NotFoundError
from backend.core.ids import new_id
from backend.security.permissions import Permission
from backend.services.audit_service import AuditService
from backend.services.event_service import EventService
from backend.services.permission_service import PermissionService


class ApprovalState(str, Enum):
    PENDING = "pending"
    GRANTED = "granted"
    REJECTED = "rejected"


# Actions that always require approval regardless of agent config.
SENSITIVE_ACTIONS = {
    "delete_crm_data", "launch_campaign", "send_email", "send_linkedin",
    "execute_calls", "spend_budget",
}


@dataclass
class ApprovalRequest:
    id: str
    tenant_id: str
    workspace_id: str
    execution_id: str
    action: str
    reason: str
    requested_by: Optional[str]
    state: ApprovalState = ApprovalState.PENDING
    decided_by: Optional[str] = None
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


class ApprovalEngine:
    def __init__(
        self, *, permissions: PermissionService, events: EventService, audit: AuditService
    ) -> None:
        self._permissions = permissions
        self._events = events
        self._audit = audit
        self._lock = threading.RLock()
        self._requests: dict[str, ApprovalRequest] = {}

    def request(
        self, ctx: RequestContext, *, execution_id: str, action: str, reason: str = ""
    ) -> ApprovalRequest:
        req = ApprovalRequest(
            id=new_id("appr"),
            tenant_id=ctx.require_tenant(),
            workspace_id=ctx.require_workspace(),
            execution_id=execution_id,
            action=action,
            reason=reason,
            requested_by=ctx.actor.id if ctx.actor else None,
        )
        with self._lock:
            self._requests[req.id] = req
        self._events.publish(
            ctx, ControlPlaneEvents.APPROVAL_REQUESTED,
            {"approval_id": req.id, "execution_id": execution_id, "action": action},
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
                if r.tenant_id == tenant and r.workspace_id == workspace
                and r.state == ApprovalState.PENDING
            ]

    def grant(self, ctx: RequestContext, approval_id: str) -> ApprovalRequest:
        self._permissions.require(ctx, Permission.APPROVE_EXECUTIONS.value)
        req = self._get(ctx, approval_id)
        if req.state != ApprovalState.PENDING:
            raise ConflictError("approval already decided")
        req.state = ApprovalState.GRANTED
        req.decided_by = ctx.actor.id if ctx.actor else None
        self._audit.record(ctx, action="ai.approval.granted", target_type="execution", target_id=req.execution_id)
        self._events.publish(ctx, ControlPlaneEvents.APPROVAL_GRANTED, {"approval_id": approval_id, "execution_id": req.execution_id})
        return req

    def reject(self, ctx: RequestContext, approval_id: str, *, reason: str = "") -> ApprovalRequest:
        self._permissions.require(ctx, Permission.APPROVE_EXECUTIONS.value)
        req = self._get(ctx, approval_id)
        if req.state != ApprovalState.PENDING:
            raise ConflictError("approval already decided")
        req.state = ApprovalState.REJECTED
        req.decided_by = ctx.actor.id if ctx.actor else None
        req.reason = reason or req.reason
        self._audit.record(ctx, action="ai.approval.rejected", target_type="execution", target_id=req.execution_id, reason=reason)
        self._events.publish(ctx, ControlPlaneEvents.APPROVAL_REJECTED, {"approval_id": approval_id, "execution_id": req.execution_id})
        return req

    def find_for_execution(self, ctx: RequestContext, execution_id: str) -> Optional[ApprovalRequest]:
        with self._lock:
            for r in self._requests.values():
                if r.execution_id == execution_id and r.tenant_id == ctx.tenant_id:
                    return r
        return None
