"""Search + background jobs + modules router (Parts 2, 13, 14)."""

from __future__ import annotations

from fastapi import APIRouter, Depends

from backend.api.dependencies import get_authenticated_context, get_kernel, get_workspace_context
from backend.bootstrap import Kernel
from backend.core.context import RequestContext

router = APIRouter(tags=["admin-ops"])


@router.get("/search")
def search(
    q: str,
    limit: int = 20,
    ctx: RequestContext = Depends(get_workspace_context),
    kernel: Kernel = Depends(get_kernel),
) -> list[dict]:
    return [h.to_dict() for h in kernel.sdk.search.query(ctx, q, limit=limit)]


@router.get("/jobs")
def list_jobs(ctx: RequestContext = Depends(get_workspace_context), kernel: Kernel = Depends(get_kernel)) -> list[dict]:
    return kernel.sdk.platform.jobs.list(ctx)


@router.post("/jobs/{name}/run")
def run_job(name: str, ctx: RequestContext = Depends(get_workspace_context), kernel: Kernel = Depends(get_kernel)) -> dict:
    return kernel.sdk.platform.jobs.run(ctx, name).to_dict()


@router.get("/jobs/runs")
def job_runs(ctx: RequestContext = Depends(get_workspace_context), kernel: Kernel = Depends(get_kernel)) -> list[dict]:
    return [r.to_dict() for r in kernel.sdk.platform.jobs.runs(ctx)]


@router.get("/modules")
def modules(ctx: RequestContext = Depends(get_authenticated_context), kernel: Kernel = Depends(get_kernel)) -> list[dict]:
    return kernel.sdk.platform.modules.list()


@router.get("/modules/graph")
def module_graph(ctx: RequestContext = Depends(get_authenticated_context), kernel: Kernel = Depends(get_kernel)) -> dict:
    return kernel.sdk.platform.modules.graph()
