"""Client service (Part 4) — customer / account management."""

from backend.services.client_service.models import Client
from backend.services.client_service.repository import InMemoryClientRepository
from backend.services.client_service.service import ClientService

__all__ = ["Client", "InMemoryClientRepository", "ClientService"]
