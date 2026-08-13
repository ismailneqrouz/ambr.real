"""External AI control plane endpoints — dispatch agents & workflows.

These endpoints do not run AI. They hand a governed, tenant-scoped request to the
ExecutionService, which enforces permission + feature + config gates and then
dispatches to external CrewAI / Temporal.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends

from backend.api.dependencies import get_kernel, get_workspace_context
from backend.bootstrap import Kernel
from backend.core.context import RequestContext
from backend.schemas.platform import (
    ExecuteAgentRequest,
    ExecuteAgentResponse,
    LaunchWorkflowRequest,
    LaunchWorkflowResponse,
)

router = APIRouter(prefix="/execution", tags=["execution"])


@router.post("/agents", response_model=ExecuteAgentResponse, status_code=202)
def execute_agent(
    body: ExecuteAgentRequest,
    ctx: RequestContext = Depends(get_workspace_context),
    kernel: Kernel = Depends(get_kernel),
) -> ExecuteAgentResponse:
    execution_id = kernel.sdk.execution.execute_agent(
        ctx, agent_type=body.agent_type, inputs=body.inputs
    )
    return ExecuteAgentResponse(execution_id=execution_id)


@router.post("/workflows", response_model=LaunchWorkflowResponse, status_code=202)
def launch_workflow(
    body: LaunchWorkflowRequest,
    ctx: RequestContext = Depends(get_workspace_context),
    kernel: Kernel = Depends(get_kernel),
) -> LaunchWorkflowResponse:
    workflow_id = kernel.sdk.execution.launch_workflow(
        ctx, workflow_type=body.workflow_type, inputs=body.inputs
    )
    return LaunchWorkflowResponse(workflow_id=workflow_id)
