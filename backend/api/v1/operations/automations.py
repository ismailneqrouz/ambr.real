"""Automations router (Parts 3, 20)."""

from __future__ import annotations

from typing import Any, Optional

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from backend.api.dependencies import get_kernel, get_workspace_context
from backend.bootstrap import Kernel
from backend.core.context import RequestContext
from backend.execution_os.automation.models import AutomationStep, TriggerKind, TriggerSpec
from backend.execution_os.automation.templates import list_templates

router = APIRouter(prefix="/automations", tags=["operations-automations"])


class TriggerBody(BaseModel):
    kind: str = "manual"
    event_type: Optional[str] = None
    cron: Optional[str] = None
    interval_seconds: Optional[int] = None


class StepBody(BaseModel):
    execution_type: str
    inputs: dict[str, Any] = Field(default_factory=dict)
    requires_approval: bool = False
    depends_on_previous: bool = True


class CreateAutomation(BaseModel):
    name: str
    trigger: TriggerBody
    steps: list[StepBody] = Field(min_length=1)
    condition: Optional[dict[str, Any]] = None
    description: str = ""


@router.get("/templates")
def templates() -> list[dict]:
    return list_templates()


@router.get("")
def list_automations(
    ctx: RequestContext = Depends(get_workspace_context), kernel: Kernel = Depends(get_kernel)
) -> list[dict]:
    return [a.to_dict() for a in kernel.sdk.exec_os.automation.list(ctx)]


@router.post("", status_code=201)
def create_automation(
    body: CreateAutomation,
    ctx: RequestContext = Depends(get_workspace_context),
    kernel: Kernel = Depends(get_kernel),
) -> dict:
    trigger = TriggerSpec(
        kind=TriggerKind(body.trigger.kind), event_type=body.trigger.event_type,
        cron=body.trigger.cron, interval_seconds=body.trigger.interval_seconds,
    )
    steps = [
        AutomationStep(
            execution_type=s.execution_type, inputs=s.inputs,
            requires_approval=s.requires_approval, depends_on_previous=s.depends_on_previous,
        )
        for s in body.steps
    ]
    automation = kernel.sdk.exec_os.automation.create(
        ctx, name=body.name, trigger=trigger, steps=steps, condition=body.condition, description=body.description
    )
    return automation.to_dict()


@router.post("/from-template/{template_key}", status_code=201)
def from_template(
    template_key: str,
    ctx: RequestContext = Depends(get_workspace_context),
    kernel: Kernel = Depends(get_kernel),
) -> dict:
    return kernel.sdk.exec_os.automation.from_template(ctx, template_key).to_dict()


@router.post("/{automation_id}/run")
def run_automation(
    automation_id: str,
    facts: dict[str, Any] | None = None,
    ctx: RequestContext = Depends(get_workspace_context),
    kernel: Kernel = Depends(get_kernel),
) -> dict:
    ids = kernel.sdk.exec_os.automation.run(ctx, automation_id, facts=facts)
    return {"created_executions": ids}


@router.post("/{automation_id}/enabled")
def set_enabled(
    automation_id: str,
    enabled: bool = True,
    ctx: RequestContext = Depends(get_workspace_context),
    kernel: Kernel = Depends(get_kernel),
) -> dict:
    return kernel.sdk.exec_os.automation.set_enabled(ctx, automation_id, enabled).to_dict()
