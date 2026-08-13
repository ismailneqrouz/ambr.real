"""Context & Memory Engine (Phase 3) — memory, knowledge, graph, grounding, isolation."""

from __future__ import annotations

import pytest

from backend.context_engine.embeddings.provider import LocalHashingEmbedder, cosine_similarity
from backend.core.errors import AuthorizationError
from backend.tests.conftest import owner_context, provision


# --- embeddings --------------------------------------------------------------

def test_embedder_is_deterministic_and_normalized():
    e = LocalHashingEmbedder(dimension=128)
    v1 = e.embed("async product demo")
    v2 = e.embed("async product demo")
    assert v1 == v2  # deterministic
    # L2-normalized -> self similarity ~1.0
    assert abs(cosine_similarity(v1, v2) - 1.0) < 1e-9


def test_embedder_similarity_reflects_overlap():
    e = LocalHashingEmbedder()
    demo = e.embed("prefers async product demos")
    related = e.embed("wants an async demo of the product")
    unrelated = e.embed("quarterly revenue forecast spreadsheet")
    assert cosine_similarity(demo, related) > cosine_similarity(demo, unrelated)


# --- semantic memory ---------------------------------------------------------

def test_memory_recall_ranks_by_relevance(kernel):
    acme = provision(kernel, slug="acme")
    ce = kernel.sdk.context_engine
    ce.memory.remember(acme.ctx, content="Jordan prefers async product demos over live calls")
    ce.memory.remember(acme.ctx, content="Procurement closes at end of Q3")
    results = ce.memory.recall(acme.ctx, "how does the buyer like demos")
    assert results
    assert "demos" in results[0].record.content


def test_memory_requires_permissions(kernel):
    acme = provision(kernel, slug="acme")
    # analyst can access memory (read) but not write it.
    analyst = kernel.sdk.identity.create_user(
        acme.ctx, email="an@acme.com", name="An", role_names=["analyst"],
        workspace_ids=[acme.workspace_id], password="password12345",
    )
    actx = owner_context(kernel, tenant_id=acme.tenant_id, user_id=analyst.id, workspace_id=acme.workspace_id)
    with pytest.raises(AuthorizationError):
        kernel.sdk.context_engine.memory.remember(actx, content="should fail")


def test_memory_is_tenant_isolated(kernel):
    acme = provision(kernel, slug="acme")
    globex = provision(kernel, slug="globex")
    kernel.sdk.context_engine.memory.remember(acme.ctx, content="Acme secret: prefers async demos")
    # Globex recall for the same query must not surface Acme's memory.
    assert kernel.sdk.context_engine.memory.recall(globex.ctx, "async demos") == []


# --- knowledge search --------------------------------------------------------

def test_knowledge_semantic_search(kernel):
    acme = provision(kernel, slug="acme")
    kernel.sdk.domains.knowledge.create_document(
        acme.ctx, title="Logistics ICP Battlecard", summary="async demos win in logistics", tags=["logistics"]
    )
    kernel.sdk.domains.knowledge.create_document(
        acme.ctx, title="Pricing Guide", summary="enterprise discount tiers", tags=["pricing"]
    )
    hits = kernel.sdk.context_engine.knowledge.search(acme.ctx, "logistics demo strategy")
    assert hits and hits[0].document.title == "Logistics ICP Battlecard"


# --- graph -------------------------------------------------------------------

def test_graph_subgraph_traversal(kernel):
    acme = provision(kernel, slug="acme")
    d = kernel.sdk.domains
    company = d.companies.create_company(acme.ctx, name="Nimbus")
    contact = d.contacts.create_contact(acme.ctx, name="Jordan", company_id=company.id)
    d.leads.create_lead(acme.ctx, company_id=company.id, contact_id=contact.id, source="inbound")

    sg = kernel.sdk.context_engine.graph.subgraph(acme.ctx, "company", company.id, depth=2)
    node_types = {n["type"] for n in sg.nodes}
    assert {"company", "contact", "lead"} <= node_types
    assert len(sg.edges) >= 2


def test_graph_is_workspace_isolated(kernel):
    acme = provision(kernel, slug="acme")
    ws2 = kernel.sdk.identity.create_workspace(acme.ctx, name="EMEA", slug="emea")
    ctx2 = acme.ctx.with_workspace(ws2.id)
    company = kernel.sdk.domains.companies.create_company(acme.ctx, name="Nimbus")
    kernel.sdk.domains.contacts.create_contact(acme.ctx, name="Jordan", company_id=company.id)
    # ws2 sees no edges for that company.
    assert kernel.sdk.context_engine.graph.subgraph(ctx2, "company", company.id).edges == []


# --- grounded context --------------------------------------------------------

def test_grounded_context_assembles_entity_world(kernel):
    acme = provision(kernel, slug="acme")
    d = kernel.sdk.domains
    ce = kernel.sdk.context_engine
    company = d.companies.create_company(acme.ctx, name="Nimbus", industry="Logistics")
    contact = d.contacts.create_contact(acme.ctx, name="Jordan", company_id=company.id)
    lead = d.leads.create_lead(acme.ctx, company_id=company.id, contact_id=contact.id, source="inbound")
    ce.memory.remember(acme.ctx, content="prefers async demos", subject_type="lead", subject_id=lead.id)

    grounded = ce.context.build(acme.ctx, entity_type="lead", entity_id=lead.id)
    assert grounded.subject_id == lead.id
    assert "company" in grounded.related
    assert grounded.memories  # relevant memory surfaced
    assert grounded.timeline  # lead has a created event


def test_context_cache_returns_cached_then_invalidates(kernel):
    acme = provision(kernel, slug="acme")
    d = kernel.sdk.domains
    ce = kernel.sdk.context_engine
    lead = d.leads.create_lead(acme.ctx, company_id="c1", source="inbound")

    ce.context.build(acme.ctx, entity_type="lead", entity_id=lead.id)
    # Second build hits the cache (same object shape).
    cached = kernel.context_engine.cache.get(acme.tenant_id, acme.workspace_id, "lead", lead.id)
    assert cached is not None
    # A domain update publishes lead.updated -> cache invalidated by the bus.
    d.leads.update(acme.ctx, lead.id, lambda l: setattr(l, "priority", "high"))
    assert kernel.context_engine.cache.get(acme.tenant_id, acme.workspace_id, "lead", lead.id) is None


# --- integration with Phase 4 ------------------------------------------------

def test_grounded_context_feeds_execution(kernel):
    acme = provision(kernel, slug="acme")
    d = kernel.sdk.domains
    company = d.companies.create_company(acme.ctx, name="Nimbus", industry="Logistics")
    lead = d.leads.create_lead(acme.ctx, company_id=company.id, source="inbound")

    kernel.sdk.ai.agents.register(
        acme.ctx, name="Lead Research Agent", workflow_name="lead_research",
        required_context=["lead", "account", "config"],
    )
    execution = kernel.sdk.ai.executions.start(
        acme.ctx, agent_name="Lead Research Agent",
        associations={"lead_id": lead.id}, expected_output={"summary": "string"},
    )
    # The execution ran through the pipeline using grounded context.
    assert execution.status.value == "COMPLETED"
