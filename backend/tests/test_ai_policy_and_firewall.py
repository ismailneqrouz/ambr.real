"""AI Control Plane — policy, budget, firewall, approvals, result validation."""

from __future__ import annotations

import pytest

from backend.ai_control_plane.context_firewall.firewall import ContextFirewall
from backend.ai_control_plane.execution.models import ExecutionStatus
from backend.core.errors import AuthorizationError
from backend.services.configuration_service import ConfigScope
from backend.tests.conftest import provision


def test_context_firewall_drops_and_redacts():
    fw = ContextFirewall()
    raw = {
        "config": {"ai.model": "gpt-4.1"},
        "account": {"email": "ceo@acme.com", "phone": "+1 312 555 0101"},
        "secret_notes": "internal only",
    }
    decision = fw.apply(raw_context=raw, required_context=["config", "account"], allow_pii=False)
    # Undeclared key is dropped.
    assert "secret_notes" in decision.dropped_keys
    assert "secret_notes" not in decision.allowed_context
    # PII in a declared key is redacted.
    assert "[redacted-email]" in str(decision.allowed_context["account"])
    assert "account" in decision.redacted_keys


def test_firewall_allows_pii_when_permitted():
    fw = ContextFirewall()
    raw = {"account": {"email": "ceo@acme.com"}}
    decision = fw.apply(raw_context=raw, required_context=["account"], allow_pii=True)
    assert decision.allowed_context["account"]["email"] == "ceo@acme.com"


def test_policy_blocks_when_agent_requires_missing_permission(kernel):
    acme = provision(kernel, slug="acme")
    # Agent requires a permission the actor does not hold.
    kernel.sdk.ai.agents.register(
        acme.ctx, name="Restricted Agent", workflow_name="wf",
        required_permissions=["can_manage_feature_flags", "can_view_leads", "does_not_exist"],
    )
    # Owner holds most perms but not the bogus one -> policy violation.
    with pytest.raises(AuthorizationError) as exc:
        kernel.sdk.ai.executions.start(acme.ctx, agent_name="Restricted Agent", expected_output={})
    assert "violations" in exc.value.details


def test_budget_enforced(kernel):
    acme = provision(kernel, slug="acme")
    kernel.sdk.ai.agents.register(acme.ctx, name="Agent", workflow_name="wf")
    # Drive the daily budget to zero via config, then starting must be blocked.
    kernel.sdk.config.set(acme.ctx, scope=ConfigScope.WORKSPACE, key="costs.monthly_budget_usd", value=0)
    with pytest.raises(AuthorizationError) as exc:
        kernel.sdk.ai.executions.start(acme.ctx, agent_name="Agent", expected_output={})
    assert any("budget" in v for v in exc.value.details["violations"])


def test_approval_flow_pauses_then_runs(kernel):
    acme = provision(kernel, slug="acme")
    kernel.sdk.ai.agents.register(acme.ctx, name="Sender", workflow_name="wf", requires_approval=True)

    execution = kernel.sdk.ai.executions.start(
        acme.ctx, agent_name="Sender", action="send_email", expected_output={"summary": "string"}
    )
    # Paused awaiting approval.
    assert execution.status == ExecutionStatus.WAITING
    pending = kernel.sdk.ai.approvals.pending(acme.ctx)
    assert len(pending) == 1

    # Approve and run.
    completed = kernel.sdk.ai.executions.approve(acme.ctx, execution.id)
    assert completed.status == ExecutionStatus.COMPLETED


def test_reject_cancels_execution(kernel):
    acme = provision(kernel, slug="acme")
    kernel.sdk.ai.agents.register(acme.ctx, name="Sender", workflow_name="wf", requires_approval=True)
    execution = kernel.sdk.ai.executions.start(acme.ctx, agent_name="Sender", action="send_email", expected_output={})
    cancelled = kernel.sdk.ai.executions.reject(acme.ctx, execution.id, reason="not now")
    assert cancelled.status == ExecutionStatus.CANCELLED


def test_result_validation_flags_low_confidence(kernel):
    acme = provision(kernel, slug="acme")
    kernel.sdk.ai.agents.register(acme.ctx, name="Scorer", workflow_name="wf")
    # expected_output requests a confidence key; the simulated connector returns 0.0
    # for numeric placeholders -> below threshold -> human review.
    execution = kernel.sdk.ai.executions.start(
        acme.ctx, agent_name="Scorer", expected_output={"confidence": "number"}
    )
    assert execution.quality.human_review_required is True
    assert execution.quality.validation_status in ("human_review", "rejected")
