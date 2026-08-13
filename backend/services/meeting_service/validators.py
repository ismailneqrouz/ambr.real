"""Meeting validators."""

from __future__ import annotations

from backend.core.errors import ValidationError
from backend.services.meeting_service.models import Meeting


def validate_meeting(meeting: Meeting) -> None:
    if not meeting.title.strip():
        raise ValidationError("meeting title is required")
    if meeting.duration_minutes <= 0:
        raise ValidationError("meeting duration must be positive")
    if not meeting.participants:
        raise ValidationError("a meeting needs at least one participant")
