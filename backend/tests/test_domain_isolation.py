"""Tenant + workspace isolation for domain entities."""

from __future__ import annotations

import pytest

from backend.core.errors import NotFoundError
from backend.tests.conftest import provision


def test_companies_isolated_across_tenants(kernel):
    acme = provision(kernel, slug="acme")
    globex = provision(kernel, slug="globex")

    acme_co = kernel.sdk.domains.companies.create_company(acme.ctx, name="Nimbus")
    globex_co = kernel.sdk.domains.companies.create_company(globex.ctx, name="Vertex")

    acme_ids = {c.id for c in kernel.sdk.domains.companies.list(acme.ctx)}
    globex_ids = {c.id for c in kernel.sdk.domains.companies.list(globex.ctx)}

    assert acme_co.id in acme_ids and acme_co.id not in globex_ids
    assert globex_co.id in globex_ids and globex_co.id not in acme_ids

    # Cross-tenant fetch behaves as not found.
    with pytest.raises(NotFoundError):
        kernel.sdk.domains.companies.get(globex.ctx, acme_co.id)


def test_leads_isolated_across_workspaces(kernel):
    acme = provision(kernel, slug="acme")
    ws2 = kernel.sdk.identity.create_workspace(acme.ctx, name="EMEA", slug="emea")
    ctx1 = acme.ctx
    ctx2 = acme.ctx.with_workspace(ws2.id)

    lead1 = kernel.sdk.domains.leads.create_lead(ctx1, company_id="c1", source="manual")
    lead2 = kernel.sdk.domains.leads.create_lead(ctx2, company_id="c2", source="manual")

    ws1_ids = {l.id for l in kernel.sdk.domains.leads.list(ctx1)}
    ws2_ids = {l.id for l in kernel.sdk.domains.leads.list(ctx2)}

    assert lead1.id in ws1_ids and lead1.id not in ws2_ids
    assert lead2.id in ws2_ids and lead2.id not in ws1_ids

    with pytest.raises(NotFoundError):
        kernel.sdk.domains.leads.get(ctx2, lead1.id)


def test_analytics_scoped_per_workspace(kernel):
    acme = provision(kernel, slug="acme")
    ws2 = kernel.sdk.identity.create_workspace(acme.ctx, name="EMEA", slug="emea")
    ctx2 = acme.ctx.with_workspace(ws2.id)

    kernel.sdk.domains.leads.create_lead(acme.ctx, company_id="c1", source="manual")
    kernel.sdk.domains.leads.create_lead(acme.ctx, company_id="c2", source="manual")

    assert kernel.sdk.domains.analytics.overview(acme.ctx)["leads"]["total"] == 2
    assert kernel.sdk.domains.analytics.overview(ctx2)["leads"]["total"] == 0
