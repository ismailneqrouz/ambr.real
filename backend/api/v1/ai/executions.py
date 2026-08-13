"""Execution Gateway router (Parts 4, 8) — the single entry point."""

from __future__ import annotations

from typing import Any, Optional

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from backend.api.dependencies import get_kernel, get_workspace_context
from backend.bootstrap import Kernel
from backend.core.context import RequestContext

router = APIRouter(prefix="/executions", tags=["ai-executions"])


class StartExecution(BaseModel):
    agent_name: str
    inputs: dict[str, Any] = Field(default_factory=dict)
    associations: dict[str, str] = Field(default_factory=dict)
    requested_model: str = ""
    requested_tool_ids: list[str] = Field(default_factory=list)
    expected_output: dict[str, Any] = Field(default_factory=dict)
    action: Optional[str] = None


class RejectBody(BaseModel):
    reason: str = ""


def _detail(e) -> dict[str, Any]:
    d = e.to_summary()
    d.update({
        "workflow_run_id": e.workflow_run_id,
        "result": e.result,
        "error": e.error,
        "telemetry": e.telemetry.__dict__,
        "token_usage": e.token_usage.__dict__,
        "cost": {**e.cost.__dict__, "total_usd": e.cost.total_usd},
        "quality": e.quality.__dict__,
    })
    return d


@router.get("")
def list_executions(
    active: bool = False,
    ctx: RequestContext = Depends(get_workspace_context),
    kernel: Kernel = Depends(get_kernel),
) -> list[dict]:
    svc = kernel.sdk.ai.executions
    items = svc.list_active(ctx) if active else svc.list(ctx)
    return [e.to_summary() for e in items]


@router.post("", status_code=202)
def start_execution(
    body: StartExecution,
    ctx: RequestContext = Depends(get_workspace_context),
    kernel: Kernel = Depends(get_kernel),
) -> dict:
    execution = kernel.sdk.ai.executions.start(
        ctx,
        agent_name=body.agent_name,
        inputs=body.inputs,
        associations=body.associations,
        requested_model=body.requested_model,
        requested_tool_ids=body.requested_tool_ids,
        expected_output=body.expected_output,
        action=body.action,
    )
    return _detail(execution)


@router.get("/{execution_id}")
def get_execution(
    execution_id: str,
    ctx: RequestContext = Depends(get_workspace_context),
    kernel: Kernel = Depends(get_kernel),
) -> dict:
    return _detail(kernel.sdk.ai.executions.get(ctx, execution_id))


@router.post("/{execution_id}/cancel")
def cancel_execution(
    execution_id: str,
    ctx: RequestContext = Depends(get_workspace_context),
    kernel: Kernel = Depends(get_kernel),
) -> dict:
    return _detail(kernel.sdk.ai.executions.cancel(ctx, execution_id))


@router.post("/{execution_id}/pause")
def pause_execution(
    execution_id: str,
    ctx: RequestContext = Depends(get_workspace_context),
    kernel: Kernel = Depends(get_kernel),
) -> dict:
    return _detail(kernel.sdk.ai.executions.pause(ctx, execution_id))


@router.post("/{execution_id}/retry")
def retry_execution(
    execution_id: str,
    ctx: RequestContext = Depends(get_workspace_context),
    kernel: Kernel = Depends(get_kernel),
) -> dict:
    return _detail(kernel.sdk.ai.executions.retry(ctx, execution_id))


@router.post("/{execution_id}/approve")
def approve_execution(
    execution_id: str,
    ctx: RequestContext = Depends(get_workspace_context),
    kernel: Kernel = Depends(get_kernel),
) -> dict:
    return _detail(kernel.sdk.ai.executions.approve(ctx, execution_id))


@router.post("/{execution_id}/reject")
def reject_execution(
    execution_id: str,
    body: RejectBody,
    ctx: RequestContext = Depends(get_workspace_context),
    kernel: Kernel = Depends(get_kernel),
) -> dict:
    return _detail(kernel.sdk.ai.executions.reject(ctx, execution_id, reason=body.reason))
