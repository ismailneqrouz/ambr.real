"""Health & readiness endpoints (unauthenticated)."""

from __future__ import annotations

from fastapi import APIRouter, Depends

from backend.api.dependencies import get_kernel
from backend.bootstrap import Kernel

router = APIRouter(tags=["health"])


@router.get("/health")
def health() -> dict:
    return {"status": "ok"}


@router.get("/ready")
def ready(kernel: Kernel = Depends(get_kernel)) -> dict:
    return {
        "status": "ready",
        "environment": kernel.settings.environment,
        "storage_mode": kernel.settings.storage_mode,
        "event_bus_mode": kernel.settings.event_bus_mode,
    }
