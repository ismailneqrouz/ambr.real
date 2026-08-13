"""Lifecycle transitions — the state machine engine (Part 13)."""

from __future__ import annotations

import pytest

from backend.core.errors import ValidationError
from backend.services.deal_service.models import DealStage
from backend.services.lead_service.models import LeadStatus
from backend.tests.conftest import provision


def test_lead_valid_forward_transition(kernel):
    acme = provision(kernel, slug="acme")
    lead = kernel.sdk.domains.leads.create_lead(acme.ctx, company_id="company_x", source="inbound")
    assert lead.status == LeadStatus.NEW

    lead = kernel.sdk.domains.leads.change_state(acme.ctx, lead.id, LeadStatus.QUALIFIED)
    assert lead.status == LeadStatus.QUALIFIED
    assert lead.version == 2  # bumped on transition


def test_lead_illegal_transition_rejected(kernel):
    acme = provision(kernel, slug="acme")
    lead = kernel.sdk.domains.leads.create_lead(acme.ctx, company_id="company_x", source="inbound")
    # NEW -> WON is not a legal edge.
    with pytest.raises(ValidationError):
        kernel.sdk.domains.leads.change_state(acme.ctx, lead.id, LeadStatus.WON)


def test_terminal_state_cannot_transition(kernel):
    acme = provision(kernel, slug="acme")
    lead = kernel.sdk.domains.leads.create_lead(acme.ctx, company_id="company_x", source="inbound")
    kernel.sdk.domains.leads.change_state(acme.ctx, lead.id, LeadStatus.QUALIFIED)
    kernel.sdk.domains.leads.change_state(acme.ctx, lead.id, LeadStatus.CONTACTED)
    # Move to LOST (terminal), then any further transition must fail.
    kernel.sdk.domains.leads.change_state(acme.ctx, lead.id, LeadStatus.LOST)
    with pytest.raises(ValidationError):
        kernel.sdk.domains.leads.change_state(acme.ctx, lead.id, LeadStatus.QUALIFIED)


def test_deal_stage_progression(kernel):
    acme = provision(kernel, slug="acme")
    deal = kernel.sdk.domains.deals.create_deal(acme.ctx, company_id="c1", value=1000, probability=0.5)
    assert deal.stage == DealStage.DISCOVERY
    deal = kernel.sdk.domains.deals.change_stage(acme.ctx, deal.id, DealStage.QUALIFICATION)
    assert deal.stage == DealStage.QUALIFICATION
    with pytest.raises(ValidationError):
        # Skipping straight to CLOSED_WON from QUALIFICATION is illegal.
        kernel.sdk.domains.deals.change_stage(acme.ctx, deal.id, DealStage.CLOSED_WON)


def test_invalid_state_name_rejected(kernel):
    acme = provision(kernel, slug="acme")
    lead = kernel.sdk.domains.leads.create_lead(acme.ctx, company_id="c1", source="manual")
    with pytest.raises(ValidationError):
        kernel.sdk.domains.leads.change_state(acme.ctx, lead.id, "BOGUS_STATE")
