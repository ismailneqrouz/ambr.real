"""Campaign service — controller for campaigns.

`start` and `complete` are convenience lifecycle helpers that emit the dedicated
CampaignStarted / CampaignCompleted events on top of the generic state change.
The launch guard (needs an audience) is enforced before READY→RUNNING.
"""

from __future__ import annotations

from typing import Any

from backend.core.context import RequestContext
from backend.core.ids import new_id
from backend.domain.base_service import DomainConfig, DomainService
from backend.security.permissions import Permission
from backend.services.audit_service import AuditService
from backend.services.campaign_service.events import CampaignEvents
from backend.services.campaign_service.lifecycle import CAMPAIGN_STATE_MACHINE
from backend.services.campaign_service.models import Campaign, CampaignStatus
from backend.services.campaign_service.repository import InMemoryCampaignRepository
from backend.services.campaign_service.validators import validate_campaign, validate_ready_to_launch
from backend.services.event_service import EventService
from backend.services.permission_service import PermissionService
from backend.services.timeline_service.service import TimelineService

_CONFIG = DomainConfig(
    entity_type="campaign",
    state_machine=CAMPAIGN_STATE_MACHINE,
    perm_view=Permission.VIEW_CAMPAIGNS.value,
    perm_edit=Permission.EDIT_CAMPAIGNS.value,
    perm_delete=Permission.EDIT_CAMPAIGNS.value,
    event_created=CampaignEvents.CREATED,
    event_updated=CampaignEvents.UPDATED,
    event_state_changed=CampaignEvents.STATE_CHANGED,
    event_deleted=CampaignEvents.DELETED,
)


class CampaignService(DomainService[Campaign]):
    def __init__(
        self,
        *,
        repository: InMemoryCampaignRepository,
        permissions: PermissionService,
        events: EventService,
        audit: AuditService,
        timeline: TimelineService,
    ) -> None:
        super().__init__(
            config=_CONFIG, repository=repository, permissions=permissions,
            events=events, audit=audit, timeline=timeline,
        )

    def create_campaign(self, ctx: RequestContext, **fields: Any) -> Campaign:
        if fields.get("owner") is None:
            fields["owner"] = ctx.actor.id if ctx.actor else None
        campaign = Campaign(id=new_id("campaign"), **fields)
        validate_campaign(campaign)
        return self.create(ctx, campaign)

    def start(self, ctx: RequestContext, campaign_id: str) -> Campaign:
        campaign = self.get(ctx, campaign_id)
        if campaign.status == CampaignStatus.DRAFT:
            campaign = self.change_state(ctx, campaign_id, CampaignStatus.READY, reason="prepared")
        validate_ready_to_launch(campaign)
        campaign = self.change_state(ctx, campaign_id, CampaignStatus.RUNNING, reason="launched")
        self._events.publish(ctx, CampaignEvents.STARTED, {"id": campaign_id})
        return campaign

    def complete(self, ctx: RequestContext, campaign_id: str) -> Campaign:
        campaign = self.change_state(ctx, campaign_id, CampaignStatus.COMPLETED, reason="completed")
        self._events.publish(ctx, CampaignEvents.COMPLETED, {"id": campaign_id})
        return campaign
