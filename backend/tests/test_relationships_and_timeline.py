"""Relationship integrity (Part 14), timeline creation (Part 12), events (Part 17)."""

from __future__ import annotations

from backend.services.lead_service.events import LeadEvents
from backend.tests.conftest import provision


def test_relationship_graph_is_built(kernel):
    acme = provision(kernel, slug="acme")
    d = kernel.sdk.domains

    company = d.companies.create_company(acme.ctx, name="Nimbus")
    contact = d.contacts.create_contact(acme.ctx, name="Jordan", company_id=company.id)
    lead = d.leads.create_lead(acme.ctx, company_id=company.id, contact_id=contact.id, source="inbound")

    # Company -> Contact
    assert contact.id in d.relationships.related_of_type(acme.ctx, "company", company.id, "contact")
    # Company -> Lead and Contact -> Lead
    assert lead.id in d.relationships.related_of_type(acme.ctx, "company", company.id, "lead")
    assert lead.id in d.relationships.related_of_type(acme.ctx, "contact", contact.id, "lead")


def test_relationships_are_workspace_scoped(kernel):
    acme = provision(kernel, slug="acme")
    ws2 = kernel.sdk.identity.create_workspace(acme.ctx, name="EMEA", slug="emea")
    ctx2 = acme.ctx.with_workspace(ws2.id)
    d = kernel.sdk.domains

    company = d.companies.create_company(acme.ctx, name="Nimbus")
    d.contacts.create_contact(acme.ctx, name="Jordan", company_id=company.id)

    # The other workspace sees no edges for that company id.
    assert d.relationships.related_of_type(ctx2, "company", company.id, "contact") == []


def test_timeline_records_lifecycle(kernel):
    acme = provision(kernel, slug="acme")
    d = kernel.sdk.domains
    lead = d.leads.create_lead(acme.ctx, company_id="c1", source="manual")
    d.leads.change_state(acme.ctx, lead.id, "QUALIFIED")

    events = [e.event_type for e in d.timeline.for_entity(acme.ctx, "lead", lead.id)]
    assert "created" in events
    assert "state_changed" in events


def test_domain_actions_publish_events(kernel):
    acme = provision(kernel, slug="acme")
    received = []
    kernel.sdk.events.subscribe(LeadEvents.QUALIFIED, lambda e: received.append(e))

    lead = kernel.sdk.domains.leads.create_lead(acme.ctx, company_id="c1", source="manual")
    kernel.sdk.domains.leads.qualify(acme.ctx, lead.id)

    assert any(e.event_type == LeadEvents.QUALIFIED for e in received)
    # Events carry tenant + workspace + actor.
    evt = received[0]
    assert evt.tenant_id == acme.tenant_id
    assert evt.workspace_id == acme.workspace_id
    assert evt.actor == acme.owner_id


def test_entity_carries_metadata_and_versioning(kernel):
    acme = provision(kernel, slug="acme")
    company = kernel.sdk.domains.companies.create_company(acme.ctx, name="Nimbus")
    assert company.version == 1
    assert company.metadata.source == "manual"
    assert company.metadata.created_by_ai is False

    updated = kernel.sdk.domains.companies.update(acme.ctx, company.id, lambda c: setattr(c, "industry", "Logistics"))
    assert updated.version == 2
