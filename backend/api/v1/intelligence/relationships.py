"""Relationships / network discovery router (Part 3, 17)."""

from __future__ import annotations

from typing import Any, Optional

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from backend.api.dependencies import get_kernel, get_workspace_context
from backend.bootstrap import Kernel
from backend.core.context import RequestContext

router = APIRouter(prefix="/relationships", tags=["intelligence-relationships"])


class ConnectionBody(BaseModel):
    from_type: str
    from_id: str
    to_type: str
    to_id: str
    kind: str
    evidence: Optional[dict[str, Any]] = None


@router.post("/discover/{company_id}")
def discover(
    company_id: str,
    ctx: RequestContext = Depends(get_workspace_context),
    kernel: Kernel = Depends(get_kernel),
) -> dict:
    return kernel.sdk.intel.relationships.discover(ctx, company_id).to_dict()


@router.get("/graph/{entity_type}/{entity_id}")
def graph(
    entity_type: str,
    entity_id: str,
    depth: int = 2,
    ctx: RequestContext = Depends(get_workspace_context),
    kernel: Kernel = Depends(get_kernel),
) -> dict:
    return kernel.sdk.intel.relationships.search(ctx, entity_type, entity_id, depth=depth)


@router.post("", status_code=201)
def create_connection(
    body: ConnectionBody,
    ctx: RequestContext = Depends(get_workspace_context),
    kernel: Kernel = Depends(get_kernel),
) -> dict:
    kernel.sdk.intel.relationships.create(ctx, **body.model_dump())
    return {"ok": True}
