"""External AI control plane — governance gates before dispatch."""

from __future__ import annotations

import pytest

from backend.core.errors import AuthorizationError, FeatureDisabledError, ValidationError
from backend.services.feature_flag_service import Feature
from backend.tests.conftest import owner_context, provision


def test_agent_execution_requires_permission(kernel):
    acme = provision(kernel, slug="acme")
    # sales_rep can execute agents; viewer cannot.
    viewer = kernel.sdk.identity.create_user(
        acme.ctx, email="v@acme.com", name="V", role_names=["viewer"],
        workspace_ids=[acme.workspace_id], password="password12345",
    )
    vctx = owner_context(kernel, tenant_id=acme.tenant_id, user_id=viewer.id, workspace_id=acme.workspace_id)
    with pytest.raises(AuthorizationError):
        kernel.sdk.execution.execute_agent(vctx, agent_type="sdr_outreach", inputs={})


def test_agent_execution_succeeds_and_returns_handle(kernel):
    acme = provision(kernel, slug="acme")
    execution_id = kernel.sdk.execution.execute_agent(
        acme.ctx, agent_type="sdr_outreach", inputs={"items": [1, 2, 3]}
    )
    assert execution_id.startswith("agentexec_")


def test_agent_execution_blocked_when_feature_disabled(kernel):
    acme = provision(kernel, slug="acme")
    kernel.sdk.features.set_workspace_override(
        acme.ctx, Feature.AI_CALLS, workspace_id=acme.workspace_id, enabled=False
    )
    with pytest.raises(FeatureDisabledError):
        kernel.sdk.execution.execute_agent(acme.ctx, agent_type="sdr_outreach", inputs={})


def test_agent_execution_respects_config_limit(kernel):
    acme = provision(kernel, slug="acme")
    from backend.services.configuration_service import ConfigScope

    kernel.sdk.config.set(acme.ctx, scope=ConfigScope.WORKSPACE, key="ai.execution_limit_per_run", value=2)
    with pytest.raises(ValidationError):
        kernel.sdk.execution.execute_agent(
            acme.ctx, agent_type="sdr_outreach", inputs={"items": [1, 2, 3]}
        )


def test_workflow_launch_emits_event_and_audit(kernel):
    acme = provision(kernel, slug="acme")
    wf = kernel.sdk.execution.launch_workflow(
        acme.ctx, workflow_type="multi_touch_campaign", inputs={}
    )
    assert wf  # non-empty workflow id
    actions = {r.action for r in kernel.sdk.audit.recent(acme.ctx)}
    assert "campaign.launched" in actions
