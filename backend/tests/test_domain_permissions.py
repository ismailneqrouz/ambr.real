"""Permission checks for the domain layer."""

from __future__ import annotations

import pytest

from backend.core.errors import AuthorizationError
from backend.tests.conftest import owner_context, provision


def _viewer_ctx(kernel, acme):
    viewer = kernel.sdk.identity.create_user(
        acme.ctx, email="viewer@acme.com", name="Viewer", role_names=["viewer"],
        workspace_ids=[acme.workspace_id], password="password12345",
    )
    return owner_context(kernel, tenant_id=acme.tenant_id, user_id=viewer.id, workspace_id=acme.workspace_id)


def test_viewer_can_read_but_not_create(kernel):
    acme = provision(kernel, slug="acme")
    company = kernel.sdk.domains.companies.create_company(acme.ctx, name="Nimbus")
    vctx = _viewer_ctx(kernel, acme)

    # Viewer holds VIEW_COMPANIES -> can list/get.
    assert any(c.id == company.id for c in kernel.sdk.domains.companies.list(vctx))
    # Viewer lacks EDIT_COMPANIES -> cannot create.
    with pytest.raises(AuthorizationError):
        kernel.sdk.domains.companies.create_company(vctx, name="Blocked")


def test_viewer_cannot_transition_lead(kernel):
    acme = provision(kernel, slug="acme")
    lead = kernel.sdk.domains.leads.create_lead(acme.ctx, company_id="c1", source="manual")
    vctx = _viewer_ctx(kernel, acme)
    # Transition requires EDIT_LEADS via the state machine's required_permission.
    with pytest.raises(AuthorizationError):
        kernel.sdk.domains.leads.change_state(vctx, lead.id, "QUALIFIED")


def test_analytics_requires_permission(kernel):
    acme = provision(kernel, slug="acme")
    vctx = _viewer_ctx(kernel, acme)  # viewer lacks VIEW_ANALYTICS
    with pytest.raises(AuthorizationError):
        kernel.sdk.domains.analytics.overview(vctx)


def test_sales_rep_can_create_lead(kernel):
    acme = provision(kernel, slug="acme")
    rep = kernel.sdk.identity.create_user(
        acme.ctx, email="rep@acme.com", name="Rep", role_names=["sales_rep"],
        workspace_ids=[acme.workspace_id], password="password12345",
    )
    rctx = owner_context(kernel, tenant_id=acme.tenant_id, user_id=rep.id, workspace_id=acme.workspace_id)
    lead = kernel.sdk.domains.leads.create_lead(rctx, company_id="c1", source="manual")
    assert lead.owner == rep.id
