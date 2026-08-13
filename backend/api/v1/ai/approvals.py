"""Approvals router (Part 10)."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from backend.api.dependencies import get_kernel, get_workspace_context
from backend.bootstrap import Kernel
from backend.core.context import RequestContext

router = APIRouter(prefix="/approvals", tags=["ai-approvals"])


class RejectBody(BaseModel):
    reason: str = ""


def _out(r) -> dict[str, Any]:
    return {
        "id": r.id, "execution_id": r.execution_id, "action": r.action, "reason": r.reason,
        "state": r.state.value, "requested_by": r.requested_by, "decided_by": r.decided_by,
        "created_at": r.created_at.isoformat(),
    }


@router.get("/pending")
def list_pending(
    ctx: RequestContext = Depends(get_workspace_context), kernel: Kernel = Depends(get_kernel)
) -> list[dict]:
    return [_out(r) for r in kernel.sdk.ai.approvals.pending(ctx)]


@router.post("/{approval_id}/grant")
def grant(
    approval_id: str,
    ctx: RequestContext = Depends(get_workspace_context),
    kernel: Kernel = Depends(get_kernel),
) -> dict:
    return _out(kernel.sdk.ai.approvals.grant(ctx, approval_id))


@router.post("/{approval_id}/reject")
def reject(
    approval_id: str,
    body: RejectBody,
    ctx: RequestContext = Depends(get_workspace_context),
    kernel: Kernel = Depends(get_kernel),
) -> dict:
    return _out(kernel.sdk.ai.approvals.reject(ctx, approval_id, reason=body.reason))
