"""Sales Intelligence (Phase 6) — signals, versioning, scores, committee, research, isolation."""

from __future__ import annotations

import pytest

from backend.core.errors import AuthorizationError, ValidationError
from backend.sales_intelligence.signals.models import SignalCategory
from backend.tests.conftest import owner_context, provision


def _company(kernel, ctx, **kwargs):
    return kernel.sdk.domains.companies.create_company(ctx, **kwargs)


# --- signals -----------------------------------------------------------------

def test_signal_collection_and_retrieval(kernel):
    acme = provision(kernel, slug="acme")
    company = _company(kernel, acme.ctx, name="Nimbus", industry="Logistics")
    kernel.sdk.intel.signals.collect(
        acme.ctx, source="crunchbase", category=SignalCategory.FUNDING,
        subject_type="company", subject_id=company.id, title="Series B", importance=0.9,
    )
    signals = kernel.sdk.intel.signals.for_subject(acme.ctx, "company", company.id)
    assert len(signals) == 1 and signals[0].category == SignalCategory.FUNDING


# --- versioning --------------------------------------------------------------

def test_intelligence_is_versioned_never_overwritten(kernel):
    acme = provision(kernel, slug="acme")
    company = _company(kernel, acme.ctx, name="Nimbus")
    kernel.sdk.intel.company.put(acme.ctx, subject_type="company", subject_id=company.id, data={"revenue": "10M"})
    r2 = kernel.sdk.intel.company.put(acme.ctx, subject_type="company", subject_id=company.id, data={"employees": 50}, merge=True)
    assert r2.version == 2
    history = kernel.sdk.intel.intelligence.history(acme.ctx, "company", company.id, "company")
    assert len(history) == 2
    # Merge preserved v1's revenue while adding employees.
    assert r2.payload["revenue"] == "10M" and r2.payload["employees"] == 50


# --- scoring -----------------------------------------------------------------

def test_composite_score_is_transparent_derived(kernel):
    acme = provision(kernel, slug="acme")
    lead = kernel.sdk.domains.leads.create_lead(acme.ctx, company_id="c1", source="inbound")
    kernel.sdk.intel.scores.put(acme.ctx, subject_type="lead", subject_id=lead.id, name="intent", raw_value=0.8, confidence=0.8)
    kernel.sdk.intel.scores.put(acme.ctx, subject_type="lead", subject_id=lead.id, name="fit", raw_value=0.6, confidence=0.7)
    composite = kernel.sdk.intel.scores.composite(
        acme.ctx, subject_type="lead", subject_id=lead.id, name="lead", components={"intent": 0.5, "fit": 0.5}
    )
    assert composite.raw_value == 0.7  # (0.8 + 0.6) / 2
    assert composite.source == "derived"
    assert "weighted_avg" in composite.calculation_source


# --- buying committee --------------------------------------------------------

def test_buying_committee_member_and_stakeholder_graph(kernel):
    acme = provision(kernel, slug="acme")
    company = _company(kernel, acme.ctx, name="Nimbus")
    contact = kernel.sdk.domains.contacts.create_contact(acme.ctx, name="Jordan", company_id=company.id)
    kernel.sdk.intel.buying_committee.upsert_member(
        acme.ctx, subject_type="company", subject_id=company.id, contact_id=contact.id,
        role="champion", influence=0.8, authority=0.6,
    )
    committee = kernel.sdk.intel.buying_committee.get(acme.ctx, "company", company.id)
    assert committee["members"][0]["role"] == "champion"
    # A committee link was written into the relationship graph.
    related = kernel.sdk.domains.relationships.related_of_type(acme.ctx, "contact", contact.id, "company")
    assert company.id in related


# --- unified context ---------------------------------------------------------

def test_unified_intelligence_assembles_all_facets(kernel):
    acme = provision(kernel, slug="acme")
    lead = kernel.sdk.domains.leads.create_lead(acme.ctx, company_id="c1", source="inbound")
    kernel.sdk.intel.profiles.put(acme.ctx, subject_type="lead", subject_id=lead.id, profile_type="psychological", data={"style": "analytical"})
    kernel.sdk.intel.scores.put(acme.ctx, subject_type="lead", subject_id=lead.id, name="intent", raw_value=0.8)
    kernel.sdk.intel.predictions.store(acme.ctx, subject_type="lead", subject_id=lead.id, prediction_type="lead_conversion", value=0.6)

    unified = kernel.sdk.intel.intelligence.get(acme.ctx, "lead", lead.id)
    assert "psychological" in unified["profiles"]
    assert "intent" in unified["scores"]
    assert "lead_conversion" in unified["predictions"]
    assert unified["confidence"] > 0


# --- research orchestrator ---------------------------------------------------

def test_research_get_context_and_submit_results(kernel):
    acme = provision(kernel, slug="acme")
    company = _company(kernel, acme.ctx, name="Nimbus")
    req = kernel.sdk.intel.research.request(acme.ctx, subject_type="company", subject_id=company.id, research_type="deep_dive")
    # Agent reads context, then stores validated results.
    _context = kernel.sdk.intel.research.get_context(acme.ctx, "company", company.id)
    completed = kernel.sdk.intel.research.submit_results(acme.ctx, req.id, {
        "facets": [{"intelligence_type": "competitive", "payload": {"top": "Acme"}, "confidence": 0.8}],
        "signals": [{"source": "news", "category": "news", "title": "Launch"}],
    })
    assert completed.status.value == "completed"
    assert "competitive" in completed.merged_facets
    # The competitive facet is now stored.
    assert kernel.sdk.intel.company.get(acme.ctx, "company", company.id) is None  # different facet
    assert kernel.sdk.intel.intelligence.record(acme.ctx, "company", company.id, "competitive") is not None


def test_research_rejects_invalid_facet(kernel):
    acme = provision(kernel, slug="acme")
    company = _company(kernel, acme.ctx, name="Nimbus")
    req = kernel.sdk.intel.research.request(acme.ctx, subject_type="company", subject_id=company.id, research_type="x")
    with pytest.raises(ValidationError):
        kernel.sdk.intel.research.submit_results(acme.ctx, req.id, {"facets": [{"intelligence_type": "competitive", "payload": {}, "confidence": 5.0}]})


# --- isolation + permissions -------------------------------------------------

def test_intelligence_is_tenant_isolated(kernel):
    acme = provision(kernel, slug="acme")
    globex = provision(kernel, slug="globex")
    company = _company(kernel, acme.ctx, name="Nimbus")
    kernel.sdk.intel.company.put(acme.ctx, subject_type="company", subject_id=company.id, data={"revenue": "50M"})
    # Globex cannot see acme's intelligence record.
    assert kernel.sdk.intel.intelligence.record(globex.ctx, "company", company.id, "company") is None


def test_write_requires_edit_permission(kernel):
    acme = provision(kernel, slug="acme")
    viewer = kernel.sdk.identity.create_user(
        acme.ctx, email="v@acme.com", name="V", role_names=["viewer"],
        workspace_ids=[acme.workspace_id], password="password12345",
    )
    vctx = owner_context(kernel, tenant_id=acme.tenant_id, user_id=viewer.id, workspace_id=acme.workspace_id)
    # viewer has can_view_intelligence but not can_edit_intelligence.
    kernel.sdk.intel.intelligence.get(vctx, "company", "c1")  # read OK
    with pytest.raises(AuthorizationError):
        kernel.sdk.intel.company.put(vctx, subject_type="company", subject_id="c1", data={"x": 1})


def test_intelligence_cache_invalidated_on_update(kernel):
    acme = provision(kernel, slug="acme")
    company = _company(kernel, acme.ctx, name="Nimbus")
    kernel.sdk.intel.intelligence.get(acme.ctx, "company", company.id)  # populates cache
    cached = kernel.sales_intelligence.cache.get(acme.tenant_id, acme.workspace_id, "company", company.id)
    assert cached is not None
    kernel.sdk.intel.company.put(acme.ctx, subject_type="company", subject_id=company.id, data={"revenue": "1M"})
    assert kernel.sales_intelligence.cache.get(acme.tenant_id, acme.workspace_id, "company", company.id) is None
