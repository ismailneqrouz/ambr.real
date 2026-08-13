"""Tool Registry router (Part 3)."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from backend.api.dependencies import get_kernel, get_workspace_context
from backend.bootstrap import Kernel
from backend.core.context import RequestContext

router = APIRouter(prefix="/tools", tags=["ai-tools"])


class ToolRegister(BaseModel):
    name: str = Field(min_length=1)
    provider: str = ""
    version: str = "1.0.0"
    authentication: str = "none"
    scopes: list[str] = Field(default_factory=list)
    required_permissions: list[str] = Field(default_factory=list)
    rate_limit_per_minute: int = 60
    unit_cost_usd: float = 0.0


class ToolExecute(BaseModel):
    payload: dict[str, Any] = Field(default_factory=dict)


def _out(t) -> dict[str, Any]:
    return {
        "id": t.id, "name": t.name, "provider": t.provider, "version": t.version,
        "authentication": t.authentication, "scopes": t.scopes,
        "rate_limit_per_minute": t.rate_limit_per_minute, "health": t.health.value,
        "latency_ms_p95": t.latency_ms_p95, "status": t.status.value, "unit_cost_usd": t.unit_cost_usd,
    }


@router.get("")
def list_tools(
    ctx: RequestContext = Depends(get_workspace_context), kernel: Kernel = Depends(get_kernel)
) -> list[dict]:
    return [_out(t) for t in kernel.sdk.ai.tools.list(ctx)]


@router.post("", status_code=201)
def register_tool(
    body: ToolRegister,
    ctx: RequestContext = Depends(get_workspace_context),
    kernel: Kernel = Depends(get_kernel),
) -> dict:
    fields = body.model_dump()
    name = fields.pop("name")
    return _out(kernel.sdk.ai.tools.register(ctx, name=name, **fields))


@router.post("/{tool_id}/execute")
def execute_tool(
    tool_id: str,
    body: ToolExecute,
    ctx: RequestContext = Depends(get_workspace_context),
    kernel: Kernel = Depends(get_kernel),
) -> dict:
    return kernel.sdk.ai.tools.execute(ctx, tool_id, body.payload)
