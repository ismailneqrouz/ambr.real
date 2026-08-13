"""Meeting lifecycle state machine."""

from __future__ import annotations

from backend.domain.state_machine import StateMachine, Transition
from backend.security.permissions import Permission
from backend.services.meeting_service.models import MeetingStatus as S

EDIT = Permission.EDIT_MEETINGS.value

MEETING_STATE_MACHINE = StateMachine(
    name="meeting",
    states=(S.SCHEDULED, S.STARTED, S.COMPLETED, S.CANCELLED),
    initial=S.SCHEDULED,
    terminal=(S.COMPLETED, S.CANCELLED),
    transitions=(
        Transition(S.SCHEDULED, S.STARTED, required_permission=EDIT),
        Transition(S.STARTED, S.COMPLETED, required_permission=EDIT),
        Transition(S.SCHEDULED, S.CANCELLED, required_permission=EDIT),
        Transition(S.STARTED, S.CANCELLED, required_permission=EDIT),
    ),
)
