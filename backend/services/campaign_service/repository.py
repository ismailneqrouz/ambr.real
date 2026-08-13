"""Campaign repository."""

from __future__ import annotations

from backend.domain.base_repository import DomainRepository
from backend.services.campaign_service.models import Campaign


class InMemoryCampaignRepository(DomainRepository[Campaign]):
    collection_name = "campaigns"
