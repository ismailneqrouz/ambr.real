"""Graph query router."""

from __future__ import annotations

from fastapi import APIRouter, Depends

from backend.api.dependencies import get_kernel, get_workspace_context
from backend.bootstrap import Kernel
from backend.core.context import RequestContext

router = APIRouter(prefix="/graph", tags=["context-graph"])


@router.get("/{entity_type}/{entity_id}")
def subgraph(
    entity_type: str,
    entity_id: str,
    depth: int = 1,
    ctx: RequestContext = Depends(get_workspace_context),
    kernel: Kernel = Depends(get_kernel),
) -> dict:
    return kernel.sdk.context_engine.graph.subgraph(ctx, entity_type, entity_id, depth=depth).to_dict()
