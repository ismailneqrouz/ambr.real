"""Client repository."""

from __future__ import annotations

from backend.domain.base_repository import DomainRepository
from backend.services.client_service.models import Client


class InMemoryClientRepository(DomainRepository[Client]):
    collection_name = "clients"
