"""Deal service — controller for deals.

Adds relationship wiring, WON/LOST convenience transitions that emit the
dedicated events, and pipeline querying used by analytics.
"""

from __future__ import annotations

from typing import Any

from backend.core.context import RequestContext
from backend.core.ids import new_id
from backend.domain.base_service import DomainConfig, DomainService
from backend.domain.relationships import RelationshipEngine
from backend.security.permissions import Permission
from backend.services.audit_service import AuditService
from backend.services.deal_service.events import DealEvents
from backend.services.deal_service.lifecycle import DEAL_STATE_MACHINE
from backend.services.deal_service.models import Deal, DealStage
from backend.services.deal_service.repository import InMemoryDealRepository
from backend.services.deal_service.validators import validate_deal
from backend.services.event_service import EventService
from backend.services.permission_service import PermissionService
from backend.services.timeline_service.service import TimelineService

_CONFIG = DomainConfig(
    entity_type="deal",
    state_machine=DEAL_STATE_MACHINE,
    perm_view=Permission.VIEW_DEALS.value,
    perm_edit=Permission.EDIT_DEALS.value,
    perm_delete=Permission.DELETE_DEALS.value,
    event_created=DealEvents.CREATED,
    event_updated=DealEvents.UPDATED,
    event_state_changed=DealEvents.STAGE_CHANGED,
    event_deleted=DealEvents.DELETED,
)


class DealService(DomainService[Deal]):
    def __init__(
        self,
        *,
        repository: InMemoryDealRepository,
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

    def create_deal(self, ctx: RequestContext, **fields: Any) -> Deal:
        if fields.get("owner") is None:
            fields["owner"] = ctx.actor.id if ctx.actor else None
        deal = Deal(id=new_id("deal"), **fields)
        validate_deal(deal)
        created = self.create(ctx, deal)
        if created.company_id:
            self._relationships.relate(
                ctx, from_type="company", from_id=created.company_id,
                to_type="deal", to_id=created.id, kind="has_deal",
            )
        if created.lead_id:
            self._relationships.relate(
                ctx, from_type="lead", from_id=created.lead_id,
                to_type="deal", to_id=created.id, kind="became_deal",
            )
        return created

    def change_stage(self, ctx: RequestContext, deal_id: str, target_stage: str, *, reason: str = "") -> Deal:
        deal = self.change_state(ctx, deal_id, target_stage, reason=reason)
        if target_stage == DealStage.CLOSED_WON:
            self._events.publish(ctx, DealEvents.WON, {"id": deal_id, "value": deal.value})
        elif target_stage == DealStage.CLOSED_LOST:
            self._events.publish(ctx, DealEvents.LOST, {"id": deal_id})
        return deal

    def pipeline(self, ctx: RequestContext) -> list[Deal]:
        """Open deals (not closed), for pipeline views and analytics."""
        return self.list(
            ctx,
            predicate=lambda d: d.status not in (DealStage.CLOSED_WON, DealStage.CLOSED_LOST),
        )
