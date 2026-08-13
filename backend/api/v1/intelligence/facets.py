"""Domain-facet intelligence router: company/contact/market/competitive/footprint
(Parts 4, 5, 9, 10, 11, 17)."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from backend.api.dependencies import get_kernel, get_workspace_context
from backend.bootstrap import Kernel
from backend.core.context import RequestContext

router = APIRouter(prefix="/facets", tags=["intelligence-facets"])

_FACETS = {"company", "contact", "competitive", "digital_footprint"}


class FacetBody(BaseModel):
    data: dict[str, Any] = Field(default_factory=dict)
    confidence: float = 0.8
    source: str = "enrichment"


def _facet(kernel: Kernel, name: str):
    return {
        "company": kernel.sdk.intel.company,
        "contact": kernel.sdk.intel.contact,
        "competitive": kernel.sdk.intel.competitive,
        "digital_footprint": kernel.sdk.intel.footprint,
    }[name]


@router.get("/{facet}/{subject_type}/{subject_id}")
def get_facet(facet: str, subject_type: str, subject_id: str, ctx: RequestContext = Depends(get_workspace_context), kernel: Kernel = Depends(get_kernel)) -> dict:
    if facet not in _FACETS:
        raise HTTPException(status_code=404, detail="unknown facet")
    record = _facet(kernel, facet).get(ctx, subject_type, subject_id)
    return record.to_dict() if record else {}


@router.put("/{facet}/{subject_type}/{subject_id}")
def put_facet(facet: str, subject_type: str, subject_id: str, body: FacetBody, ctx: RequestContext = Depends(get_workspace_context), kernel: Kernel = Depends(get_kernel)) -> dict:
    if facet not in _FACETS:
        raise HTTPException(status_code=404, detail="unknown facet")
    return _facet(kernel, facet).put(ctx, subject_type=subject_type, subject_id=subject_id, **body.model_dump()).to_dict()


@router.get("/market")
def get_market(ctx: RequestContext = Depends(get_workspace_context), kernel: Kernel = Depends(get_kernel)) -> dict:
    record = kernel.sdk.intel.market.get(ctx, "workspace", ctx.require_workspace())
    return record.to_dict() if record else {}
