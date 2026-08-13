"""Deal repository."""

from __future__ import annotations

from backend.domain.base_repository import DomainRepository
from backend.services.deal_service.models import Deal


class InMemoryDealRepository(DomainRepository[Deal]):
    collection_name = "deals"
