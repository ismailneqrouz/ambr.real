"""Contact repository."""

from __future__ import annotations

from backend.domain.base_repository import DomainRepository
from backend.services.contact_service.models import Contact


class InMemoryContactRepository(DomainRepository[Contact]):
    collection_name = "contacts"
