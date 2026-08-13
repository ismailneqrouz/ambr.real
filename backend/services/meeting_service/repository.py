"""Meeting repository."""

from __future__ import annotations

from backend.domain.base_repository import DomainRepository
from backend.services.meeting_service.models import Meeting


class InMemoryMeetingRepository(DomainRepository[Meeting]):
    collection_name = "meetings"
