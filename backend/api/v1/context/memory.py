"""Semantic memory router."""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from backend.api.dependencies import get_kernel, get_workspace_context
from backend.bootstrap import Kernel
from backend.context_engine.memory.models import MemoryKind
from backend.core.context import RequestContext

router = APIRouter(prefix="/memory", tags=["context-memory"])


class RememberBody(BaseModel):
    content: str = Field(min_length=1)
    kind: str = "semantic"
    subject_type: Optional[str] = None
    subject_id: Optional[str] = None
    importance: float = 0.5
    source: str = "manual"


def _mem_out(m) -> dict:
    return {
        "id": m.id, "kind": m.kind.value, "content": m.content, "subject_type": m.subject_type,
        "subject_id": m.subject_id, "importance": m.importance, "source": m.source,
    }


@router.post("", status_code=201)
def remember(
    body: RememberBody,
    ctx: RequestContext = Depends(get_workspace_context),
    kernel: Kernel = Depends(get_kernel),
) -> dict:
    record = kernel.sdk.context_engine.memory.remember(
        ctx, content=body.content, kind=MemoryKind(body.kind),
        subject_type=body.subject_type, subject_id=body.subject_id,
        importance=body.importance, source=body.source,
    )
    return _mem_out(record)


@router.get("/recall")
def recall(
    q: str,
    top_k: int = 5,
    subject_type: Optional[str] = None,
    subject_id: Optional[str] = None,
    ctx: RequestContext = Depends(get_workspace_context),
    kernel: Kernel = Depends(get_kernel),
) -> list[dict]:
    results = kernel.sdk.context_engine.memory.recall(
        ctx, q, top_k=top_k, subject_type=subject_type, subject_id=subject_id
    )
    return [{**_mem_out(r.record), "score": r.score} for r in results]


@router.delete("/{memory_id}", status_code=204)
def forget(
    memory_id: str,
    ctx: RequestContext = Depends(get_workspace_context),
    kernel: Kernel = Depends(get_kernel),
) -> None:
    kernel.sdk.context_engine.memory.forget(ctx, memory_id)
