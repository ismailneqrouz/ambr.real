"""Meeting service (Part 10) — meeting management."""

from backend.services.meeting_service.models import Meeting
from backend.services.meeting_service.repository import InMemoryMeetingRepository
from backend.services.meeting_service.service import MeetingService

__all__ = ["Meeting", "InMemoryMeetingRepository", "MeetingService"]
