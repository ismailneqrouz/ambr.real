"""Lead service (Part 6) — the core AMBR sales object."""

from backend.services.lead_service.models import Lead
from backend.services.lead_service.repository import InMemoryLeadRepository
from backend.services.lead_service.service import LeadService

__all__ = ["Lead", "InMemoryLeadRepository", "LeadService"]
