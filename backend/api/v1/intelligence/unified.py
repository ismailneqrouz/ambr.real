"""Unified intelligence router (Part 1, 17)."""

from __future__ import annotations

from fastapi import APIRouter, Depends

from backend.api.dependencies import get_kernel, get_workspace_context
from backend.bootstrap import Kernel
from backend.core.context import RequestContext

router = APIRouter(tags=["intelligence"])


@router.get("/{subject_type}/{subject_id}")
def unified(
    subject_type: str,
    subject_id: str,
    ctx: RequestContext = Depends(get_workspace_context),
    kernel: Kernel = Depends(get_kernel),
) -> dict:
    """The full unified intelligence for an entity — 'give me the current context'."""
    return kernel.sdk.intel.intelligence.get(ctx, subject_type, subject_id)


@router.get("/{subject_type}/{subject_id}/records")
def records(
    subject_type: str,
    subject_id: str,
    ctx: RequestContext = Depends(get_workspace_context),
    kernel: Kernel = Depends(get_kernel),
) -> list[dict]:
    return [r.to_dict() for r in kernel.sdk.intel.intelligence.list_records(ctx, subject_type, subject_id)]


@router.get("/{subject_type}/{subject_id}/record/{intelligence_type}/history")
def record_history(
    subject_type: str,
    subject_id: str,
    intelligence_type: str,
    ctx: RequestContext = Depends(get_workspace_context),
    kernel: Kernel = Depends(get_kernel),
) -> list[dict]:
    return [v.to_dict() for v in kernel.sdk.intel.intelligence.history(ctx, subject_type, subject_id, intelligence_type)]
