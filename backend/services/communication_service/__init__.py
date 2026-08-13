"""Communication service (Part 9) — unified communication layer."""

from backend.services.communication_service.models import Communication
from backend.services.communication_service.repository import InMemoryCommunicationRepository
from backend.services.communication_service.service import CommunicationService

__all__ = ["Communication", "InMemoryCommunicationRepository", "CommunicationService"]
