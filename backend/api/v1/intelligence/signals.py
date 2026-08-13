"""Signals router (Part 2, 17)."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from backend.api.dependencies import get_kernel, get_workspace_context
from backend.bootstrap import Kernel
from backend.core.context import RequestContext
from backend.sales_intelligence.signals.models import SignalCategory

router = APIRouter(prefix="/signals", tags=["intelligence-signals"])


class CollectSignal(BaseModel):
    source: str
    category: str = "other"
    subject_type: str
    subject_id: str
    title: str = ""
    summary: str = ""
    payload: dict[str, Any] = Field(default_factory=dict)
    confidence: float = 0.7
    importance: float = 0.5


@router.post("", status_code=201)
def collect(
    body: CollectSignal,
    ctx: RequestContext = Depends(get_workspace_context),
    kernel: Kernel = Depends(get_kernel),
) -> dict:
    signal = kernel.sdk.intel.signals.collect(
        ctx, source=body.source, category=SignalCategory(body.category),
        subject_type=body.subject_type, subject_id=body.subject_id, title=body.title,
        summary=body.summary, payload=body.payload, confidence=body.confidence, importance=body.importance,
    )
    return signal.to_dict()


@router.get("/recent")
def recent(
    limit: int = 100,
    ctx: RequestContext = Depends(get_workspace_context),
    kernel: Kernel = Depends(get_kernel),
) -> list[dict]:
    return [s.to_dict() for s in kernel.sdk.intel.signals.recent(ctx, limit=limit)]
