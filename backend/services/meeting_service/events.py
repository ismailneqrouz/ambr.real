"""Meeting domain events."""

from __future__ import annotations


class MeetingEvents:
    BOOKED = "meeting.booked"
    UPDATED = "meeting.updated"
    COMPLETED = "meeting.completed"
    STATE_CHANGED = "meeting.state_changed"
    DELETED = "meeting.deleted"
