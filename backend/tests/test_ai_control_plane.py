"""AI Control Plane — registration, lifecycle, workflow, isolation (Part 23)."""

from __future__ import annotations

import pytest

from backend.ai_control_plane.execution.models import ExecutionStatus
from backend.core.errors import AuthorizationError, NotFoundError
from backend.tests.conftest import owner_context, provision


def _register_agent(kernel, ctx, *, name="Lead Research Agent", requires_approval=False, tools=None):
    tool_ids = []
    if tools:
        for t in tools:
            tool_ids.append(kernel.sdk.ai.tools.register(ctx, name=t, provider=t, unit_cost_usd=0.01).id)
    agent = kernel.sdk.ai.agents.register(
        ctx, name=name, workflow_name="wf_" + name.lower().replace(" ", "_"),
        required_context=["config", "account"], allowed_tools=tool_ids,
        required_permissions=["can_view_leads"], requires_approval=requires_approval,
    )
    return agent, tool_ids


def test_agent_and_tool_registration(kernel):
    acme = provision(kernel, slug="acme")
    agent, tools = _register_agent(kernel, acme.ctx, tools=["apollo"])
    assert agent.id.startswith("agent_")
    assert kernel.sdk.ai.agents.get_by_name(acme.ctx, agent.name).id == agent.id
    assert len(kernel.sdk.ai.tools.list(acme.ctx)) == 1


def test_execution_completes_full_lifecycle(kernel):
    acme = provision(kernel, slug="acme")
    _register_agent(kernel, acme.ctx, tools=["apollo"])
    lead = kernel.sdk.domains.leads.create_lead(acme.ctx, company_id="c1", source="inbound")

    execution = kernel.sdk.ai.executions.start(
        acme.ctx, agent_name="Lead Research Agent",
        inputs={"q": "acme"}, associations={"lead_id": lead.id},
        expected_output={"summary": "string"},
    )
    assert execution.status == ExecutionStatus.COMPLETED
    assert execution.workflow_id  # a Temporal workflow was started
    assert execution.telemetry.total_ms >= 0
    assert execution.token_usage.total_tokens > 0


def test_workflow_record_created(kernel):
    acme = provision(kernel, slug="acme")
    _register_agent(kernel, acme.ctx)
    kernel.sdk.ai.executions.start(acme.ctx, agent_name="Lead Research Agent", expected_output={})
    records = kernel.control_plane.temporal.list_records(tenant_id=acme.tenant_id)
    assert len(records) == 1
    assert records[0].status == "completed"


def test_start_requires_permission(kernel):
    acme = provision(kernel, slug="acme")
    _register_agent(kernel, acme.ctx)
    # A viewer lacks can_start_executions.
    viewer = kernel.sdk.identity.create_user(
        acme.ctx, email="v@acme.com", name="V", role_names=["viewer"],
        workspace_ids=[acme.workspace_id], password="password12345",
    )
    vctx = owner_context(kernel, tenant_id=acme.tenant_id, user_id=viewer.id, workspace_id=acme.workspace_id)
    with pytest.raises(AuthorizationError):
        kernel.sdk.ai.executions.start(vctx, agent_name="Lead Research Agent", expected_output={})


def test_executions_are_workspace_isolated(kernel):
    acme = provision(kernel, slug="acme")
    _register_agent(kernel, acme.ctx)
    ws2 = kernel.sdk.identity.create_workspace(acme.ctx, name="EMEA", slug="emea")
    ctx2 = acme.ctx.with_workspace(ws2.id)

    execution = kernel.sdk.ai.executions.start(acme.ctx, agent_name="Lead Research Agent", expected_output={})
    # ws2 cannot see or fetch ws1's execution.
    assert all(e.id != execution.id for e in kernel.sdk.ai.executions.list(ctx2))
    with pytest.raises(NotFoundError):
        kernel.sdk.ai.executions.get(ctx2, execution.id)


def test_executions_are_tenant_isolated(kernel):
    acme = provision(kernel, slug="acme")
    globex = provision(kernel, slug="globex")
    _register_agent(kernel, acme.ctx)
    kernel.sdk.ai.executions.start(acme.ctx, agent_name="Lead Research Agent", expected_output={})
    # globex has no such agent and cannot see acme's executions.
    assert kernel.sdk.ai.agents.get_by_name(globex.ctx, "Lead Research Agent") is None
    assert kernel.sdk.ai.executions.list(globex.ctx) == []


def test_cost_and_telemetry_recorded(kernel):
    acme = provision(kernel, slug="acme")
    _register_agent(kernel, acme.ctx, tools=["apollo"])
    kernel.sdk.ai.executions.start(acme.ctx, agent_name="Lead Research Agent", expected_output={})
    assert kernel.sdk.ai.cost.summary(acme.ctx)["daily_usd"] > 0
    assert kernel.sdk.ai.telemetry.summary(acme.ctx)["executions"] == 1
