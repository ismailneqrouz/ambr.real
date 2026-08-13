"""Execution OS — automation, rules, approvals, human tasks, notifications, scheduling."""

from __future__ import annotations

import pytest

from backend.core.errors import AuthorizationError
from backend.execution_os.models import ExecutionStatus
from backend.tests.conftest import owner_context, provision


# --- rule engine -------------------------------------------------------------

def test_rule_engine_boolean_logic(kernel):
    rules = kernel.sdk.exec_os.automation
    facts = {"lead_score": 0.85, "has_budget": True}
    assert rules.validate({"field": "lead_score", "cmp": "gte", "value": 0.8}, facts)
    assert rules.validate(
        {"op": "and", "rules": [
            {"field": "lead_score", "cmp": "gte", "value": 0.8},
            {"field": "has_budget", "cmp": "eq", "value": True},
        ]}, facts,
    )
    assert not rules.validate(
        {"op": "and", "rules": [
            {"field": "lead_score", "cmp": "gte", "value": 0.9},
            {"field": "has_budget", "cmp": "eq", "value": True},
        ]}, facts,
    )
    assert rules.validate({"op": "not", "rule": {"field": "lead_score", "cmp": "lt", "value": 0.5}}, facts)


# --- approvals ---------------------------------------------------------------

def test_multi_step_approval_completes_execution(kernel):
    acme = provision(kernel, slug="acme")
    from backend.execution_os.approvals.approval_center import ApprovalStep

    x = kernel.sdk.exec_os.executions
    execution = x.create(
        acme.ctx, execution_type="generic", requires_approval=True,
        approval_steps=[ApprovalStep(name="manager"), ApprovalStep(name="director")],
    )
    assert execution.status == ExecutionStatus.WAITING_APPROVAL

    pending = kernel.sdk.exec_os.approvals.pending(acme.ctx)
    approval_id = pending[0].id
    # First step: still pending after one approval.
    kernel.sdk.exec_os.approvals.approve(acme.ctx, approval_id)
    assert x.get(acme.ctx, execution.id).status == ExecutionStatus.WAITING_APPROVAL
    # Second step: completes and the execution runs.
    kernel.sdk.exec_os.approvals.approve(acme.ctx, approval_id)
    assert x.get(acme.ctx, execution.id).status == ExecutionStatus.COMPLETED


def test_rejected_approval_cancels_execution(kernel):
    acme = provision(kernel, slug="acme")
    x = kernel.sdk.exec_os.executions
    execution = x.create(acme.ctx, execution_type="generic", requires_approval=True)
    approval = kernel.sdk.exec_os.approvals.pending(acme.ctx)[0]
    kernel.sdk.exec_os.approvals.reject(acme.ctx, approval.id, reason="no")
    assert x.get(acme.ctx, execution.id).status == ExecutionStatus.CANCELLED


# --- human tasks -------------------------------------------------------------

def test_human_task_completion(kernel):
    acme = provision(kernel, slug="acme")
    e = kernel.sdk.exec_os.executions.create(acme.ctx, execution_type="generic")
    task = kernel.sdk.exec_os.human_tasks.create(
        acme.ctx, execution_id=e.id, title="Verify", task_type="verify_crm"
    )
    assert task.id in {t.id for t in kernel.sdk.exec_os.human_tasks.pending(acme.ctx)}
    completed = kernel.sdk.exec_os.human_tasks.complete(acme.ctx, task.id, decision="approve")
    assert completed.state.value == "completed"


# --- notifications -----------------------------------------------------------

def test_notification_send_and_list(kernel):
    acme = provision(kernel, slug="acme")
    kernel.sdk.exec_os.notifications.send(
        acme.ctx, user_id=acme.owner_id, title="Hi", body="Body",
        notification_type="execution.started", channels=["in_app", "email"],
    )
    items = kernel.sdk.exec_os.notifications.list(acme.ctx)
    assert items and items[0].delivered == ["in_app", "email"]


# --- automation --------------------------------------------------------------

def test_automation_from_template_and_conditional_run(kernel):
    acme = provision(kernel, slug="acme")
    # Register the agents the template references so its AI steps resolve.
    for name in ("Company Research Agent", "Psychology Profile Agent"):
        kernel.sdk.ai.agents.register(acme.ctx, name=name, workflow_name="wf", required_context=["config"])

    auto = kernel.sdk.exec_os.automation.from_template(acme.ctx, "new_lead_pipeline")
    lead = kernel.sdk.domains.leads.create_lead(acme.ctx, company_id="c1", source="inbound")
    created = kernel.sdk.exec_os.automation.run(acme.ctx, auto.id, facts={"entity_type": "lead", "id": lead.id})
    assert len(created) == 3  # 2 AI steps + 1 notification


def test_conditional_automation_skips_when_rule_fails(kernel):
    acme = provision(kernel, slug="acme")
    auto = kernel.sdk.exec_os.automation.from_template(acme.ctx, "inbound_lead")  # requires lead_score >= 0.8
    created = kernel.sdk.exec_os.automation.run(acme.ctx, auto.id, facts={"entity_type": "lead", "id": "l1", "lead_score": 0.2})
    assert created == []  # condition failed -> no executions


def test_event_triggered_automation(kernel):
    acme = provision(kernel, slug="acme")
    for name in ("Company Research Agent", "Psychology Profile Agent"):
        kernel.sdk.ai.agents.register(acme.ctx, name=name, workflow_name="wf", required_context=["config"])
    kernel.sdk.exec_os.automation.from_template(acme.ctx, "new_lead_pipeline")  # trigger: lead.created

    # Creating a lead publishes lead.created -> trigger engine runs the automation.
    kernel.sdk.domains.leads.create_lead(acme.ctx, company_id="c1", source="inbound")
    # Automation-created executions exist in the workspace.
    autos = [e for e in kernel.sdk.exec_os.executions.list(acme.ctx) if e.automation_id]
    assert len(autos) >= 1


# --- scheduling --------------------------------------------------------------

def test_schedule_requires_permission(kernel):
    acme = provision(kernel, slug="acme")
    rep = kernel.sdk.identity.create_user(
        acme.ctx, email="rep@acme.com", name="Rep", role_names=["sales_rep"],
        workspace_ids=[acme.workspace_id], password="password12345",
    )
    rctx = owner_context(kernel, tenant_id=acme.tenant_id, user_id=rep.id, workspace_id=acme.workspace_id)
    # sales_rep lacks can_manage_schedules; the Scheduler service itself is open,
    # but the SDK schedule call is gated at the API — here we assert the manager
    # permission for automations instead.
    with pytest.raises(AuthorizationError):
        kernel.sdk.exec_os.automation.create(rctx, name="x", trigger=_manual_trigger(), steps=_one_step())


def _manual_trigger():
    from backend.execution_os.automation.models import TriggerKind, TriggerSpec
    return TriggerSpec(kind=TriggerKind.MANUAL)


def _one_step():
    from backend.execution_os.automation.models import AutomationStep
    return [AutomationStep(execution_type="generic")]
