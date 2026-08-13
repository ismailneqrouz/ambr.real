"""Lead repository."""

from __future__ import annotations

from backend.domain.base_repository import DomainRepository
from backend.services.lead_service.models import Lead


class InMemoryLeadRepository(DomainRepository[Lead]):
    collection_name = "leads"
