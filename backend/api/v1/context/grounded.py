"""Grounded context router."""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from backend.api.dependencies import get_kernel, get_workspace_context
from backend.bootstrap import Kernel
from backend.core.context import RequestContext

router = APIRouter(tags=["context"])


class GroundedRequest(BaseModel):
    entity_type: str
    entity_id: str
    query: Optional[str] = None
    depth: int = 1


@router.post("/grounded")
def build_grounded(
    body: GroundedRequest,
    ctx: RequestContext = Depends(get_workspace_context),
    kernel: Kernel = Depends(get_kernel),
) -> dict:
    grounded = kernel.sdk.context_engine.context.build(
        ctx, entity_type=body.entity_type, entity_id=body.entity_id, query=body.query, depth=body.depth
    )
    return grounded.to_dict()
