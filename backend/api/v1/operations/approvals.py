"""Approval Center router (Part 11)."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from backend.api.dependencies import get_kernel, get_workspace_context
from backend.bootstrap import Kernel
from backend.core.context import RequestContext

router = APIRouter(prefix="/approvals", tags=["operations-approvals"])


class DecisionBody(BaseModel):
    comment: str = ""
    reason: str = ""


@router.get("/pending")
def pending(
    ctx: RequestContext = Depends(get_workspace_context), kernel: Kernel = Depends(get_kernel)
) -> list[dict]:
    return [a.to_dict() for a in kernel.sdk.exec_os.approvals.pending(ctx)]


@router.post("/{approval_id}/approve")
def approve(
    approval_id: str,
    body: DecisionBody,
    ctx: RequestContext = Depends(get_workspace_context),
    kernel: Kernel = Depends(get_kernel),
) -> dict:
    return kernel.sdk.exec_os.approvals.approve(ctx, approval_id, comment=body.comment).to_dict()


@router.post("/{approval_id}/reject")
def reject(
    approval_id: str,
    body: DecisionBody,
    ctx: RequestContext = Depends(get_workspace_context),
    kernel: Kernel = Depends(get_kernel),
) -> dict:
    return kernel.sdk.exec_os.approvals.reject(ctx, approval_id, reason=body.reason).to_dict()


@router.post("/{approval_id}/escalate")
def escalate(
    approval_id: str,
    ctx: RequestContext = Depends(get_workspace_context),
    kernel: Kernel = Depends(get_kernel),
) -> dict:
    return kernel.sdk.exec_os.approvals.escalate(ctx, approval_id).to_dict()
