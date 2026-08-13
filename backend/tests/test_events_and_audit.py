"""Event backbone + audit trail."""

from __future__ import annotations

from backend.events.types import EventType
from backend.tests.conftest import provision


def test_provisioning_emits_events(kernel):
    acme = provision(kernel, slug="acme")
    events = kernel.services.events._bus._repository.list_for_tenant(acme.tenant_id)  # noqa: SLF001
    types = {e.event_type for e in events}
    assert EventType.TENANT_CREATED.value in types
    assert EventType.WORKSPACE_CREATED.value in types
    assert EventType.USER_CREATED.value in types


def test_events_are_tenant_scoped(kernel):
    acme = provision(kernel, slug="acme")
    globex = provision(kernel, slug="globex")

    acme_events = kernel.services.events._bus._repository.list_for_tenant(acme.tenant_id)  # noqa: SLF001
    for e in acme_events:
        assert e.tenant_id == acme.tenant_id
        assert e.tenant_id != globex.tenant_id


def test_role_change_is_audited(kernel):
    acme = provision(kernel, slug="acme")
    user = kernel.sdk.identity.create_user(
        acme.ctx, email="rep@acme.com", name="Rep", role_names=["sales_rep"],
        workspace_ids=[acme.workspace_id], password="password12345",
    )
    kernel.sdk.identity.assign_roles(acme.ctx, user.id, ["sales_manager"])

    audit_actions = [r.action for r in kernel.sdk.audit.recent(acme.ctx)]
    assert "permission.changed" in audit_actions


def test_subscriber_receives_published_event(kernel):
    acme = provision(kernel, slug="acme")
    received = []
    kernel.sdk.events.subscribe(EventType.SESSION_STARTED.value, lambda e: received.append(e))
    kernel.sdk.sessions.start(acme.ctx)
    assert any(e.event_type == EventType.SESSION_STARTED.value for e in received)
