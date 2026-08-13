"""Deal service (Part 7) — opportunity / deal management."""

from backend.services.deal_service.models import Deal
from backend.services.deal_service.repository import InMemoryDealRepository
from backend.services.deal_service.service import DealService

__all__ = ["Deal", "InMemoryDealRepository", "DealService"]
