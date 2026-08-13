"""Observability + health + analytics router (Parts 3, 5, 6, 15)."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from fastapi.responses import PlainTextResponse

from backend.api.dependencies import get_kernel, get_authenticated_context
from backend.bootstrap import Kernel
from backend.core.context import RequestContext

router = APIRouter(tags=["admin-observability"])


@router.get("/health")
def health(
    ctx: RequestContext = Depends(get_authenticated_context), kernel: Kernel = Depends(get_kernel)
) -> dict:
    return kernel.sdk.platform.health.overview(ctx)


@router.get("/metrics")
def metrics(
    ctx: RequestContext = Depends(get_authenticated_context), kernel: Kernel = Depends(get_kernel)
) -> dict:
    return kernel.sdk.platform.observability.metrics()


@router.get("/metrics/prometheus", response_class=PlainTextResponse)
def prometheus(
    ctx: RequestContext = Depends(get_authenticated_context), kernel: Kernel = Depends(get_kernel)
) -> str:
    return kernel.sdk.platform.observability.prometheus()


@router.get("/traces")
def traces(
    trace_id: str | None = None,
    ctx: RequestContext = Depends(get_authenticated_context),
    kernel: Kernel = Depends(get_kernel),
) -> list[dict]:
    return kernel.sdk.platform.observability.traces(trace_id=trace_id)


@router.get("/analytics")
def analytics(
    ctx: RequestContext = Depends(get_authenticated_context), kernel: Kernel = Depends(get_kernel)
) -> dict:
    return kernel.sdk.platform.analytics.overview(ctx)
