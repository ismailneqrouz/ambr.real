"""Unified semantic search router."""

from __future__ import annotations

from fastapi import APIRouter, Depends

from backend.api.dependencies import get_kernel, get_workspace_context
from backend.bootstrap import Kernel
from backend.core.context import RequestContext

router = APIRouter(tags=["context"])


@router.get("/search")
def semantic_search(
    q: str,
    top_k: int = 8,
    ctx: RequestContext = Depends(get_workspace_context),
    kernel: Kernel = Depends(get_kernel),
) -> list[dict]:
    return [r.to_dict() for r in kernel.sdk.context_engine.search.search(ctx, q, top_k=top_k)]
