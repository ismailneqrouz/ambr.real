"""Contact service (Part 5) — people at companies."""

from backend.services.contact_service.models import Contact
from backend.services.contact_service.repository import InMemoryContactRepository
from backend.services.contact_service.service import ContactService

__all__ = ["Contact", "InMemoryContactRepository", "ContactService"]
