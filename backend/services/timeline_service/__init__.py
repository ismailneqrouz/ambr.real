"""Timeline service (Part 12).

A universal, append-only history for every business object. Every lifecycle
action (create, update, state change, delete) and notable domain event produces a
`TimelineEntry`. The frontend renders these directly, so a Lead's story — created
→ enriched → email sent → reply → meeting → proposal — is one query, not a join
across a dozen tables.
"""

from backend.services.timeline_service.models import TimelineEntry
from backend.services.timeline_service.repository import InMemoryTimelineRepository
from backend.services.timeline_service.service import TimelineService

__all__ = ["TimelineEntry", "InMemoryTimelineRepository", "TimelineService"]
