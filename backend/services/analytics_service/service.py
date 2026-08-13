"""Analytics service."""

from __future__ import annotations

from collections import Counter
from typing import Any

from backend.core.context import RequestContext
from backend.security.permissions import Permission
from backend.services.campaign_service.repository import InMemoryCampaignRepository
from backend.services.communication_service.repository import InMemoryCommunicationRepository
from backend.services.deal_service.models import DealStage
from backend.services.deal_service.repository import InMemoryDealRepository
from backend.services.lead_service.models import LeadStatus
from backend.services.lead_service.repository import InMemoryLeadRepository
from backend.services.meeting_service.repository import InMemoryMeetingRepository
from backend.services.permission_service import PermissionService


class AnalyticsService:
    def __init__(
        self,
        *,
        permissions: PermissionService,
        leads: InMemoryLeadRepository,
        deals: InMemoryDealRepository,
        campaigns: InMemoryCampaignRepository,
        communications: InMemoryCommunicationRepository,
        meetings: InMemoryMeetingRepository,
    ) -> None:
        self._permissions = permissions
        self._leads = leads
        self._deals = deals
        self._campaigns = campaigns
        self._communications = communications
        self._meetings = meetings

    def overview(self, ctx: RequestContext) -> dict[str, Any]:
        self._permissions.require(ctx, Permission.VIEW_ANALYTICS.value)

        leads = self._leads.list(ctx)
        deals = self._deals.list(ctx)
        campaigns = self._campaigns.list(ctx)
        comms = self._communications.list(ctx)
        meetings = self._meetings.list(ctx)

        # --- lead funnel -----------------------------------------------------
        funnel = Counter(l.status for l in leads)
        won_leads = funnel.get(LeadStatus.WON, 0)
        lead_conversion = (won_leads / len(leads)) if leads else 0.0

        # --- pipeline --------------------------------------------------------
        open_deals = [d for d in deals if d.status not in (DealStage.CLOSED_WON, DealStage.CLOSED_LOST)]
        pipeline_value = sum(d.value for d in open_deals)
        weighted_pipeline = sum(d.value * d.probability for d in open_deals)
        won_deals = [d for d in deals if d.status == DealStage.CLOSED_WON]
        deal_conversion = (len(won_deals) / len(deals)) if deals else 0.0
        won_value = sum(d.value for d in won_deals)

        return {
            "leads": {
                "total": len(leads),
                "by_status": dict(funnel),
                "won": won_leads,
                "conversion_rate": round(lead_conversion, 3),
            },
            "deals": {
                "total": len(deals),
                "open": len(open_deals),
                "by_stage": dict(Counter(d.status for d in deals)),
                "pipeline_value": pipeline_value,
                "weighted_pipeline_value": round(weighted_pipeline, 2),
                "won": len(won_deals),
                "won_value": won_value,
                "conversion_rate": round(deal_conversion, 3),
            },
            "activity": {
                "communications": len(comms),
                "communications_by_type": dict(Counter(c.type for c in comms)),
                "meetings": len(meetings),
            },
            "campaigns": {
                "total": len(campaigns),
                "by_status": dict(Counter(c.status for c in campaigns)),
            },
        }
