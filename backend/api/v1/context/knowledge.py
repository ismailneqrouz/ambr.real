"""Knowledge semantic search router."""

from __future__ import annotations

from fastapi import APIRouter, Depends

from backend.api.dependencies import get_kernel, get_workspace_context
from backend.bootstrap import Kernel
from backend.core.context import RequestContext

router = APIRouter(prefix="/knowledge", tags=["context-knowledge"])


@router.get("/search")
def search(
    q: str,
    top_k: int = 5,
    ctx: RequestContext = Depends(get_workspace_context),
    kernel: Kernel = Depends(get_kernel),
) -> list[dict]:
    hits = kernel.sdk.context_engine.knowledge.search(ctx, q, top_k=top_k)
    return [
        {"id": h.document.id, "title": h.document.title, "summary": h.document.summary, "score": h.score}
        for h in hits
    ]
