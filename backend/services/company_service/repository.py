"""Company repository."""

from __future__ import annotations

from backend.domain.base_repository import DomainRepository
from backend.services.company_service.models import Company


class InMemoryCompanyRepository(DomainRepository[Company]):
    collection_name = "companies"
