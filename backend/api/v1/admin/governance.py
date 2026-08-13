"""Data protection router (Part 10)."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from backend.api.dependencies import get_kernel, get_workspace_context
from backend.bootstrap import Kernel
from backend.core.context import RequestContext

router = APIRouter(prefix="/data-protection", tags=["admin-governance"])


class SubjectBody(BaseModel):
    subject_type: str
    subject_id: str
    reason: str = ""


@router.get("/retention")
def retention(ctx: RequestContext = Depends(get_workspace_context), kernel: Kernel = Depends(get_kernel)) -> dict:
    return kernel.sdk.platform.data_protection.retention(ctx)


@router.post("/export")
def export_subject(body: SubjectBody, ctx: RequestContext = Depends(get_workspace_context), kernel: Kernel = Depends(get_kernel)) -> dict:
    return kernel.sdk.platform.data_protection.export(ctx, subject_type=body.subject_type, subject_id=body.subject_id)


@router.post("/erase")
def erase_subject(body: SubjectBody, ctx: RequestContext = Depends(get_workspace_context), kernel: Kernel = Depends(get_kernel)) -> dict:
    return kernel.sdk.platform.data_protection.erase(ctx, subject_type=body.subject_type, subject_id=body.subject_id, reason=body.reason)
