"""Scheduler router (Parts 5, 21)."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Optional

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from backend.api.dependencies import get_kernel, get_workspace_context
from backend.bootstrap import Kernel
from backend.core.context import RequestContext
from backend.security.permissions import Permission

router = APIRouter(prefix="/schedules", tags=["operations-schedules"])


class ScheduleBody(BaseModel):
    execution_type: str
    inputs: dict[str, Any] = Field(default_factory=dict)
    run_at: Optional[datetime] = None
    interval_seconds: Optional[int] = None
    cron: Optional[str] = None


@router.get("")
def list_schedules(
    ctx: RequestContext = Depends(get_workspace_context), kernel: Kernel = Depends(get_kernel)
) -> list[dict]:
    return [j.to_dict() for j in kernel.sdk.exec_os.scheduler.list(ctx)]


@router.post("", status_code=201)
def create_schedule(
    body: ScheduleBody,
    ctx: RequestContext = Depends(get_workspace_context),
    kernel: Kernel = Depends(get_kernel),
) -> dict:
    kernel.sdk.permissions.require(ctx, Permission.MANAGE_SCHEDULES.value)
    job = kernel.sdk.exec_os.scheduler.schedule(
        ctx, execution_type=body.execution_type, inputs=body.inputs,
        run_at=body.run_at, interval_seconds=body.interval_seconds, cron=body.cron,
    )
    return job.to_dict()


@router.delete("/{job_id}", status_code=204)
def cancel_schedule(
    job_id: str,
    ctx: RequestContext = Depends(get_workspace_context),
    kernel: Kernel = Depends(get_kernel),
) -> None:
    kernel.sdk.permissions.require(ctx, Permission.MANAGE_SCHEDULES.value)
    kernel.sdk.exec_os.scheduler.cancel(ctx, job_id)
