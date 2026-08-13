"""Communication repository."""

from __future__ import annotations

from backend.domain.base_repository import DomainRepository
from backend.services.communication_service.models import Communication


class InMemoryCommunicationRepository(DomainRepository[Communication]):
    collection_name = "communications"
