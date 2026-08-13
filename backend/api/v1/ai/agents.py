"""Agent Registry router (Part 2)."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from backend.api.dependencies import get_kernel, get_workspace_context
from backend.bootstrap import Kernel
from backend.core.context import RequestContext

router = APIRouter(prefix="/agents", tags=["ai-agents"])


class AgentRegister(BaseModel):
    name: str = Field(min_length=1)
    version: str = "1.0.0"
    provider: str = "crewai"
    workflow_name: str = ""
    description: str = ""
    capabilities: list[str] = Field(default_factory=list)
    required_context: list[str] = Field(default_factory=list)
    allowed_tools: list[str] = Field(default_factory=list)
    required_permissions: list[str] = Field(default_factory=list)
    memory_access: str = "read"
    priority: int = 5
    tags: list[str] = Field(default_factory=list)
    requires_approval: bool = False


def _out(a) -> dict[str, Any]:
    return {
        "id": a.id, "name": a.name, "version": a.version, "provider": a.provider,
        "workflow_name": a.workflow_name, "description": a.description,
        "capabilities": a.capabilities, "required_context": a.required_context,
        "allowed_tools": a.allowed_tools, "required_permissions": a.required_permissions,
        "memory_access": a.memory_access, "priority": a.priority, "health": a.health.value,
        "status": a.status.value, "tags": a.tags, "requires_approval": a.requires_approval,
    }


@router.get("")
def list_agents(
    ctx: RequestContext = Depends(get_workspace_context), kernel: Kernel = Depends(get_kernel)
) -> list[dict]:
    return [_out(a) for a in kernel.sdk.ai.agents.list(ctx)]


@router.post("", status_code=201)
def register_agent(
    body: AgentRegister,
    ctx: RequestContext = Depends(get_workspace_context),
    kernel: Kernel = Depends(get_kernel),
) -> dict:
    fields = body.model_dump()
    name = fields.pop("name")
    return _out(kernel.sdk.ai.agents.register(ctx, name=name, **fields))


@router.get("/{agent_id}")
def get_agent(
    agent_id: str,
    ctx: RequestContext = Depends(get_workspace_context),
    kernel: Kernel = Depends(get_kernel),
) -> dict:
    return _out(kernel.sdk.ai.agents.get(ctx, agent_id))
