"""Timeline router — universal entity history."""

from __future__ import annotations

from fastapi import APIRouter, Depends

from backend.api.dependencies import get_kernel, get_workspace_context
from backend.bootstrap import Kernel
from backend.core.context import RequestContext
from backend.services.timeline_service.models import TimelineEntry

router = APIRouter(prefix="/timeline", tags=["timeline"])


def _out(e: TimelineEntry) -> dict:
    return e.to_dict()


@router.get("/recent")
def recent(
    limit: int = 100,
    ctx: RequestContext = Depends(get_workspace_context),
    kernel: Kernel = Depends(get_kernel),
) -> list[dict]:
    return [_out(e) for e in kernel.sdk.domains.timeline.recent(ctx, limit=limit)]


@router.get("/{entity_type}/{entity_id}")
def for_entity(
    entity_type: str,
    entity_id: str,
    ctx: RequestContext = Depends(get_workspace_context),
    kernel: Kernel = Depends(get_kernel),
) -> list[dict]:
    return [_out(e) for e in kernel.sdk.domains.timeline.for_entity(ctx, entity_type, entity_id)]
