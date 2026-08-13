"""Campaign service (Part 8) — campaign infrastructure (data layer only).

This owns the *structure* of a campaign. Actual multi-step execution runs on
external Temporal workflows via the Phase 1 ExecutionService — this service does
not run campaigns, it models them.
"""

from backend.services.campaign_service.models import Campaign
from backend.services.campaign_service.repository import InMemoryCampaignRepository
from backend.services.campaign_service.service import CampaignService

__all__ = ["Campaign", "InMemoryCampaignRepository", "CampaignService"]
