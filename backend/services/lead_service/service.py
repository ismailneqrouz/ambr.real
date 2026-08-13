"""Lead service — controller for the core sales object.

Adds domain-specific operations on top of the generic engine: relationship
wiring on create, convenience lifecycle helpers (qualify/contact), and score
ingestion from external agents. Conversion to a Deal is emitted as an event and
returned as a signal; the Deal is created by the Deal service (domains stay
independent — see `orchestration` at the API layer).
"""

from __future__ import annotations

from typing import Any

from backend.core.context import RequestContext
from backend.core.ids import new_id
from backend.domain.base_service import DomainConfig, DomainService
from backend.domain.relationships import RelationshipEngine
from backend.security.permissions import Permission
from backend.services.audit_service import AuditService
from backend.services.event_service import EventService
from backend.services.lead_service.events import LeadEvents
from backend.services.lead_service.lifecycle import LEAD_STATE_MACHINE
from backend.services.lead_service.models import Lead, LeadStatus
from backend.services.lead_service.repository import InMemoryLeadRepository
from backend.services.lead_service.validators import validate_lead
from backend.services.permission_service import PermissionService
from backend.services.timeline_service.service import TimelineService

_CONFIG = DomainConfig(
    entity_type="lead",
    state_machine=LEAD_STATE_MACHINE,
    perm_view=Permission.VIEW_LEADS.value,
    perm_edit=Permission.EDIT_LEADS.value,
    perm_delete=Permission.DELETE_LEADS.value,
    event_created=LeadEvents.CREATED,
    event_updated=LeadEvents.UPDATED,
    event_state_changed=LeadEvents.STATE_CHANGED,
    event_deleted=LeadEvents.DELETED,
)


class LeadService(DomainService[Lead]):
    def __init__(
        self,
        *,
        repository: InMemoryLeadRepository,
        permissions: PermissionService,
        events: EventService,
        audit: AuditService,
        timeline: TimelineService,
        relationships: RelationshipEngine,
    ) -> None:
        super().__init__(
            config=_CONFIG, repository=repository, permissions=permissions,
            events=events, audit=audit, timeline=timeline,
        )
        self._relationships = relationships

    def create_lead(self, ctx: RequestContext, **fields: Any) -> Lead:
        if "owner" not in fields or fields["owner"] is None:
            fields["owner"] = ctx.actor.id if ctx.actor else None
        lead = Lead(id=new_id("lead"), **fields)
        validate_lead(lead)
        created = self.create(ctx, lead)
        if created.company_id:
            self._relationships.relate(
                ctx, from_type="company", from_id=created.company_id,
                to_type="lead", to_id=created.id, kind="has_lead",
            )
        if created.contact_id:
            self._relationships.relate(
                ctx, from_type="contact", from_id=created.contact_id,
                to_type="lead", to_id=created.id, kind="has_lead",
            )
        return created

    # --- lifecycle conveniences ----------------------------------------------

    def qualify(self, ctx: RequestContext, lead_id: str) -> Lead:
        lead = self.change_state(ctx, lead_id, LeadStatus.QUALIFIED, reason="qualified")
        self._events.publish(ctx, LeadEvents.QUALIFIED, {"id": lead_id})
        return lead

    def mark_contacted(self, ctx: RequestContext, lead_id: str) -> Lead:
        lead = self.change_state(ctx, lead_id, LeadStatus.CONTACTED, reason="first contact")
        self._events.publish(ctx, LeadEvents.CONTACTED, {"id": lead_id})
        return lead

    def convert(self, ctx: RequestContext, lead_id: str) -> Lead:
        """Mark a lead WON and signal conversion (Deal created by Deal service)."""
        lead = self.change_state(ctx, lead_id, LeadStatus.WON, reason="converted")
        self._events.publish(ctx, LeadEvents.CONVERTED, {"id": lead_id, "company_id": lead.company_id})
        return lead

    # --- external agent score ingestion --------------------------------------

    def apply_scores(self, ctx: RequestContext, lead_id: str, scores: dict[str, float], *, source: str = "ai") -> Lead:
        def _apply(lead: Lead) -> None:
            for name in ("lead_score", "intent_score", "fit_score", "engagement_score"):
                if scores.get(name) is not None:
                    setattr(lead, name, float(scores[name]))
            lead.metadata.source = source
            lead.metadata.created_by_ai = source == "ai"

        return self.update(ctx, lead_id, _apply)

    def list_for_company(self, ctx: RequestContext, company_id: str) -> list[Lead]:
        return self.list(ctx, predicate=lambda l: l.company_id == company_id)
