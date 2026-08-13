"""Meeting service — controller for meetings."""

from __future__ import annotations

from typing import Any

from backend.core.context import RequestContext
from backend.core.ids import new_id
from backend.domain.base_service import DomainConfig, DomainService
from backend.domain.relationships import RelationshipEngine
from backend.security.permissions import Permission
from backend.services.audit_service import AuditService
from backend.services.event_service import EventService
from backend.services.meeting_service.events import MeetingEvents
from backend.services.meeting_service.lifecycle import MEETING_STATE_MACHINE
from backend.services.meeting_service.models import Meeting, MeetingStatus
from backend.services.meeting_service.repository import InMemoryMeetingRepository
from backend.services.meeting_service.validators import validate_meeting
from backend.services.permission_service import PermissionService
from backend.services.timeline_service.service import TimelineService

_CONFIG = DomainConfig(
    entity_type="meeting",
    state_machine=MEETING_STATE_MACHINE,
    perm_view=Permission.VIEW_MEETINGS.value,
    perm_edit=Permission.EDIT_MEETINGS.value,
    perm_delete=Permission.EDIT_MEETINGS.value,
    event_created=MeetingEvents.BOOKED,
    event_updated=MeetingEvents.UPDATED,
    event_state_changed=MeetingEvents.STATE_CHANGED,
    event_deleted=MeetingEvents.DELETED,
)


class MeetingService(DomainService[Meeting]):
    def __init__(
        self,
        *,
        repository: InMemoryMeetingRepository,
        permissions: PermissionService,
        events: EventService,
        audit: AuditService,
        timeline: TimelineService,
        relationships: RelationshipEngine,
    ) -> None:
        super().__init__(
            config=_CONFIG, repository=repository, permissions=permissions,
            events=events, audit=audit, timeline=timeline,
        )
        self._relationships = relationships

    def book(self, ctx: RequestContext, **fields: Any) -> Meeting:
        meeting = Meeting(id=new_id("meeting"), **fields)
        validate_meeting(meeting)
        created = self.create(ctx, meeting)  # emits MeetingEvents.BOOKED via event_created
        if created.lead_id:
            self._relationships.relate(
                ctx, from_type="lead", from_id=created.lead_id,
                to_type="meeting", to_id=created.id, kind="scheduled",
            )
        return created

    def complete(self, ctx: RequestContext, meeting_id: str, *, notes: str = "") -> Meeting:
        if notes:
            self.update(ctx, meeting_id, lambda m: setattr(m, "notes", notes))
        meeting = self.change_state(ctx, meeting_id, MeetingStatus.COMPLETED, reason="completed")
        self._events.publish(ctx, MeetingEvents.COMPLETED, {"id": meeting_id})
        return meeting

    def list_for_lead(self, ctx: RequestContext, lead_id: str) -> list[Meeting]:
        return self.list(ctx, predicate=lambda m: m.lead_id == lead_id)
