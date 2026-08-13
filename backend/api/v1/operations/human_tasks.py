"""Human Tasks router (Part 12)."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from backend.api.dependencies import get_kernel, get_workspace_context
from backend.bootstrap import Kernel
from backend.core.context import RequestContext

router = APIRouter(prefix="/human-tasks", tags=["operations-human-tasks"])


class CompleteBody(BaseModel):
    decision: str
    comment: str = ""


@router.get("/pending")
def pending(
    ctx: RequestContext = Depends(get_workspace_context), kernel: Kernel = Depends(get_kernel)
) -> list[dict]:
    return [t.to_dict() for t in kernel.sdk.exec_os.human_tasks.pending(ctx)]


@router.post("/{task_id}/complete")
def complete(
    task_id: str,
    body: CompleteBody,
    ctx: RequestContext = Depends(get_workspace_context),
    kernel: Kernel = Depends(get_kernel),
) -> dict:
    return kernel.sdk.exec_os.human_tasks.complete(
        ctx, task_id, decision=body.decision, comment=body.comment
    ).to_dict()
