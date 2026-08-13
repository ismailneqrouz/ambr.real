"""Control Plane SDK (Part 21).

Extends AMBR's internal language with the AI Control Plane surface. Grouped under
`sdk.ai`, with the most-used namespaces also exposed at the top level of the SDK
so callers can write `sdk.execution.start(...)`, `sdk.agents.list(...)`,
`sdk.tools.execute(...)`, `sdk.workflow.signal(...)`, `sdk.cost.track(...)`,
`sdk.health.check(...)`, `sdk.policy.validate(...)`, `sdk.learning.store(...)`.

Every method takes an explicit RequestContext — the control plane is auditable and
never relies on ambient state.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from backend.ai_control_plane.control_plane import AIControlPlane
from backend.core.context import RequestContext


class ExecutionsNamespace:
    def __init__(self, cp: AIControlPlane) -> None:
        self._cp = cp

    def start(self, ctx: RequestContext, *, agent_name: str, **kwargs: Any):
        return self._cp.gateway.start_execution(ctx, agent_name=agent_name, **kwargs)

    def get(self, ctx: RequestContext, execution_id: str):
        return self._cp.executions.get(ctx, execution_id)

    def list(self, ctx: RequestContext, **kwargs: Any):
        return self._cp.executions.list(ctx, **kwargs)

    def list_active(self, ctx: RequestContext):
        return self._cp.executions.list_active(ctx)

    def cancel(self, ctx: RequestContext, execution_id: str):
        return self._cp.gateway.cancel_execution(ctx, execution_id)

    def pause(self, ctx: RequestContext, execution_id: str):
        return self._cp.gateway.pause_execution(ctx, execution_id)

    def retry(self, ctx: RequestContext, execution_id: str):
        return self._cp.gateway.retry_execution(ctx, execution_id)

    def approve(self, ctx: RequestContext, execution_id: str):
        return self._cp.gateway.approve_and_run(ctx, execution_id)

    def reject(self, ctx: RequestContext, execution_id: str, *, reason: str = ""):
        return self._cp.gateway.reject_execution(ctx, execution_id, reason=reason)


class AgentsNamespace:
    def __init__(self, cp: AIControlPlane) -> None:
        self._cp = cp

    def register(self, ctx: RequestContext, *, name: str, **fields: Any):
        return self._cp.agents.register(ctx, name=name, **fields)

    def get(self, ctx: RequestContext, agent_id: str):
        return self._cp.agents.get(ctx, agent_id)

    def get_by_name(self, ctx: RequestContext, name: str):
        return self._cp.agents.get_by_name(ctx, name)

    def list(self, ctx: RequestContext):
        return self._cp.agents.list(ctx)

    def set_status(self, ctx: RequestContext, agent_id: str, status):
        return self._cp.agents.set_status(ctx, agent_id, status)


class ToolsNamespace:
    def __init__(self, cp: AIControlPlane) -> None:
        self._cp = cp

    def register(self, ctx: RequestContext, *, name: str, **fields: Any):
        return self._cp.tools.register(ctx, name=name, **fields)

    def list(self, ctx: RequestContext):
        return self._cp.tools.list(ctx)

    def get(self, ctx: RequestContext, tool_id: str):
        return self._cp.tools.get(ctx, tool_id)

    def execute(self, ctx: RequestContext, tool_id: str, payload: dict[str, Any]):
        return self._cp.tools.execute(ctx, tool_id, payload)


class WorkflowNamespace:
    def __init__(self, cp: AIControlPlane) -> None:
        self._cp = cp

    def signal(self, ctx: RequestContext, workflow_id: str, signal: str):
        return self._cp.temporal.signal_workflow(workflow_id, signal)

    def query(self, ctx: RequestContext, workflow_id: str):
        return self._cp.temporal.query_workflow(workflow_id)

    def cancel(self, ctx: RequestContext, workflow_id: str):
        return self._cp.temporal.cancel_workflow(workflow_id)

    def list(self, ctx: RequestContext):
        return self._cp.temporal.list_records(tenant_id=ctx.require_tenant())


class CostNamespace:
    def __init__(self, cp: AIControlPlane) -> None:
        self._cp = cp

    def summary(self, ctx: RequestContext):
        return self._cp.cost.summary(ctx)

    def track(self, ctx: RequestContext, *, agent_name: str, cost):
        return self._cp.cost.track(ctx, agent_name=agent_name, cost=cost)

    def remaining(self, ctx: RequestContext):
        return self._cp.cost.remaining_daily(ctx)


class HealthNamespace:
    def __init__(self, cp: AIControlPlane) -> None:
        self._cp = cp

    def check(self, ctx: RequestContext):
        return self._cp.health.overview(ctx)

    def report(self, ctx: RequestContext, *, dependency: str, state, **kwargs: Any):
        return self._cp.health.report(ctx, dependency=dependency, state=state, **kwargs)


class PolicyNamespace:
    def __init__(self, cp: AIControlPlane) -> None:
        self._cp = cp

    def validate(self, ctx: RequestContext, **kwargs: Any):
        return self._cp.policy.evaluate(ctx, **kwargs)


class LearningNamespace:
    def __init__(self, cp: AIControlPlane) -> None:
        self._cp = cp

    def store(self, ctx: RequestContext, **kwargs: Any):
        return self._cp.learning.store(ctx, **kwargs)

    def list(self, ctx: RequestContext):
        return self._cp.learning.list_for_tenant(ctx)


class ApprovalsNamespace:
    def __init__(self, cp: AIControlPlane) -> None:
        self._cp = cp

    def pending(self, ctx: RequestContext):
        return self._cp.approvals.list_pending(ctx)

    def grant(self, ctx: RequestContext, approval_id: str):
        return self._cp.approvals.grant(ctx, approval_id)

    def reject(self, ctx: RequestContext, approval_id: str, *, reason: str = ""):
        return self._cp.approvals.reject(ctx, approval_id, reason=reason)


class ResourcesNamespace:
    def __init__(self, cp: AIControlPlane) -> None:
        self._cp = cp

    def snapshot(self, ctx: RequestContext):
        return self._cp.resources.snapshot(ctx)


class TelemetryNamespace:
    def __init__(self, cp: AIControlPlane) -> None:
        self._cp = cp

    def summary(self, ctx: RequestContext):
        return self._cp.telemetry.summary(ctx)


@dataclass
class ControlPlaneSDK:
    executions: ExecutionsNamespace
    agents: AgentsNamespace
    tools: ToolsNamespace
    workflow: WorkflowNamespace
    cost: CostNamespace
    health: HealthNamespace
    policy: PolicyNamespace
    learning: LearningNamespace
    approvals: ApprovalsNamespace
    resources: ResourcesNamespace
    telemetry: TelemetryNamespace


def build_control_plane_sdk(cp: AIControlPlane) -> ControlPlaneSDK:
    return ControlPlaneSDK(
        executions=ExecutionsNamespace(cp),
        agents=AgentsNamespace(cp),
        tools=ToolsNamespace(cp),
        workflow=WorkflowNamespace(cp),
        cost=CostNamespace(cp),
        health=HealthNamespace(cp),
        policy=PolicyNamespace(cp),
        learning=LearningNamespace(cp),
        approvals=ApprovalsNamespace(cp),
        resources=ResourcesNamespace(cp),
        telemetry=TelemetryNamespace(cp),
    )
