"""Queues, resources, and metrics router (Parts 9, 10, 18)."""

from __future__ import annotations

from fastapi import APIRouter, Depends

from backend.api.dependencies import get_kernel, get_workspace_context
from backend.bootstrap import Kernel
from backend.core.context import RequestContext

router = APIRouter(tags=["operations-monitoring"])


@router.get("/queues")
def queues(
    ctx: RequestContext = Depends(get_workspace_context), kernel: Kernel = Depends(get_kernel)
) -> list[dict]:
    return kernel.sdk.exec_os.queues.snapshots(ctx)


@router.get("/resources")
def resources(
    ctx: RequestContext = Depends(get_workspace_context), kernel: Kernel = Depends(get_kernel)
) -> dict:
    snap = kernel.sdk.exec_os.resources.snapshot(ctx)
    return {
        "running": snap.running, "max_concurrency": snap.max_concurrency,
        "capacity_used": snap.capacity_used, "throttled": snap.throttled,
        "per_queue": snap.per_queue,
    }


@router.get("/metrics")
def metrics(
    ctx: RequestContext = Depends(get_workspace_context), kernel: Kernel = Depends(get_kernel)
) -> dict:
    return kernel.sdk.exec_os.metrics.overview(ctx)
