"""Execution OS (Phase 5) — lifecycle, queues, priority, dependencies, recovery."""

from __future__ import annotations

import pytest

from backend.core.errors import AuthorizationError
from backend.execution_os.models import ExecutionPriority, ExecutionStatus
from backend.execution_os.priority.priority_engine import PriorityEngine
from backend.tests.conftest import owner_context, provision


def test_generic_execution_completes(kernel):
    acme = provision(kernel, slug="acme")
    e = kernel.sdk.exec_os.executions.create(acme.ctx, execution_type="generic", inputs={"x": 1})
    assert e.status == ExecutionStatus.COMPLETED
    assert e.result["echo"] == {"x": 1}
    assert e.version >= 2  # transitioned at least once


def test_execution_routed_to_queue(kernel):
    acme = provision(kernel, slug="acme")
    e = kernel.sdk.exec_os.executions.create(acme.ctx, execution_type="notification.send",
                                             inputs={"title": "hi", "body": "there"})
    assert e.queue == "notification"


def test_idempotent_create(kernel):
    acme = provision(kernel, slug="acme")
    a = kernel.sdk.exec_os.executions.create(acme.ctx, execution_type="generic", idempotency_key="k1")
    b = kernel.sdk.exec_os.executions.create(acme.ctx, execution_type="generic", idempotency_key="k1")
    assert a.id == b.id  # same key returns the same execution


def test_dependency_chain_runs_in_order(kernel):
    acme = provision(kernel, slug="acme")
    x = kernel.sdk.exec_os.executions
    a = x.create(acme.ctx, execution_type="generic", inputs={"n": 1})
    b = x.create(acme.ctx, execution_type="generic", inputs={"n": 2}, depends_on=[a.id])
    assert a.status == ExecutionStatus.COMPLETED
    # B was created after A completed, so it unblocked and completed too.
    assert x.get(acme.ctx, b.id).status == ExecutionStatus.COMPLETED


def test_blocked_until_dependency_completes(kernel):
    acme = provision(kernel, slug="acme")
    x = kernel.sdk.exec_os.executions
    # Depend on a not-yet-existing execution id → BLOCKED.
    b = x.create(acme.ctx, execution_type="generic", depends_on=["bexec_missing"])
    assert b.status == ExecutionStatus.BLOCKED


def test_priority_engine_orders_hot_leads_first():
    engine = PriorityEngine()
    from backend.execution_os.models import BusinessExecution

    hot = BusinessExecution(id="a", priority=ExecutionPriority.NORMAL)
    cold = BusinessExecution(id="b", priority=ExecutionPriority.NORMAL)
    hot_score = engine.score(hot, signals={"lead_score": 0.9, "deal_value": 100000})
    cold_score = engine.score(cold, signals={"lead_score": 0.1})
    assert hot_score < cold_score  # lower score runs first


def test_create_requires_permission(kernel):
    acme = provision(kernel, slug="acme")
    viewer = kernel.sdk.identity.create_user(
        acme.ctx, email="v@acme.com", name="V", role_names=["viewer"],
        workspace_ids=[acme.workspace_id], password="password12345",
    )
    vctx = owner_context(kernel, tenant_id=acme.tenant_id, user_id=viewer.id, workspace_id=acme.workspace_id)
    with pytest.raises(AuthorizationError):
        kernel.sdk.exec_os.executions.create(vctx, execution_type="generic")


def test_recovery_requeues_and_completes(kernel):
    acme = provision(kernel, slug="acme")
    x = kernel.sdk.exec_os.executions
    e = x.create(acme.ctx, execution_type="generic")
    # Force it back to RUNNING to simulate an interrupted execution.
    repo = kernel.execution_os.manager._repo  # noqa: SLF001
    stored = repo.find_by_id(e.id, acme.ctx)
    stored.status = ExecutionStatus.RUNNING
    repo.save(stored, acme.ctx)
    recovered = x.recover(acme.ctx)
    assert any(r.id == e.id for r in recovered)
    assert x.get(acme.ctx, e.id).status == ExecutionStatus.COMPLETED


def test_executions_are_workspace_isolated(kernel):
    acme = provision(kernel, slug="acme")
    ws2 = kernel.sdk.identity.create_workspace(acme.ctx, name="EMEA", slug="emea")
    ctx2 = acme.ctx.with_workspace(ws2.id)
    e = kernel.sdk.exec_os.executions.create(acme.ctx, execution_type="generic")
    assert all(x.id != e.id for x in kernel.sdk.exec_os.executions.list(ctx2))


def test_executions_are_tenant_isolated(kernel):
    acme = provision(kernel, slug="acme")
    globex = provision(kernel, slug="globex")
    kernel.sdk.exec_os.executions.create(acme.ctx, execution_type="generic")
    assert kernel.sdk.exec_os.executions.list(globex.ctx) == []


def test_metrics_reflect_executions(kernel):
    acme = provision(kernel, slug="acme")
    for _ in range(3):
        kernel.sdk.exec_os.executions.create(acme.ctx, execution_type="generic")
    metrics = kernel.sdk.exec_os.metrics.overview(acme.ctx)
    assert metrics["total"] == 3
    assert metrics["success_rate"] == 1.0
