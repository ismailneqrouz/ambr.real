"""Research orchestrator router (Part 16, 17)."""

from __future__ import annotations

from typing import Any, Optional

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from backend.api.dependencies import get_kernel, get_workspace_context
from backend.bootstrap import Kernel
from backend.core.context import RequestContext

router = APIRouter(prefix="/research", tags=["intelligence-research"])


class ResearchRequestBody(BaseModel):
    subject_type: str
    subject_id: str
    research_type: str
    agent_name: Optional[str] = None


class SubmitResultsBody(BaseModel):
    facets: list[dict[str, Any]] = Field(default_factory=list)
    signals: list[dict[str, Any]] = Field(default_factory=list)


@router.get("")
def list_requests(
    ctx: RequestContext = Depends(get_workspace_context), kernel: Kernel = Depends(get_kernel)
) -> list[dict]:
    return [r.to_dict() for r in kernel.sdk.intel.research.list(ctx)]


@router.post("", status_code=201)
def request_research(
    body: ResearchRequestBody,
    ctx: RequestContext = Depends(get_workspace_context),
    kernel: Kernel = Depends(get_kernel),
) -> dict:
    return kernel.sdk.intel.research.request(ctx, **body.model_dump()).to_dict()


@router.get("/context/{subject_type}/{subject_id}")
def get_context(
    subject_type: str,
    subject_id: str,
    ctx: RequestContext = Depends(get_workspace_context),
    kernel: Kernel = Depends(get_kernel),
) -> dict:
    return kernel.sdk.intel.research.get_context(ctx, subject_type, subject_id)


@router.post("/{request_id}/results")
def submit_results(
    request_id: str,
    body: SubmitResultsBody,
    ctx: RequestContext = Depends(get_workspace_context),
    kernel: Kernel = Depends(get_kernel),
) -> dict:
    return kernel.sdk.intel.research.submit_results(ctx, request_id, body.model_dump()).to_dict()
