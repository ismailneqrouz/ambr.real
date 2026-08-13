"""Monitoring router — cost, health, telemetry, resources (Parts 14, 15, 16, 18)."""

from __future__ import annotations

from fastapi import APIRouter, Depends

from backend.api.dependencies import get_kernel, get_workspace_context
from backend.bootstrap import Kernel
from backend.core.context import RequestContext

router = APIRouter(tags=["ai-monitoring"])


@router.get("/cost")
def cost(
    ctx: RequestContext = Depends(get_workspace_context), kernel: Kernel = Depends(get_kernel)
) -> dict:
    return kernel.sdk.ai.cost.summary(ctx)


@router.get("/health")
def health(
    ctx: RequestContext = Depends(get_workspace_context), kernel: Kernel = Depends(get_kernel)
) -> dict:
    return kernel.sdk.ai.health.check(ctx)


@router.get("/telemetry")
def telemetry(
    ctx: RequestContext = Depends(get_workspace_context), kernel: Kernel = Depends(get_kernel)
) -> dict:
    return kernel.sdk.ai.telemetry.summary(ctx)


@router.get("/resources")
def resources(
    ctx: RequestContext = Depends(get_workspace_context), kernel: Kernel = Depends(get_kernel)
) -> dict:
    snap = kernel.sdk.ai.resources.snapshot(ctx)
    return {
        "running": snap.running, "queued": snap.queued, "max_concurrency": snap.max_concurrency,
        "capacity_used": snap.capacity_used, "throttled": snap.throttled,
    }
