"""Communication lifecycle state machine."""

from __future__ import annotations

from backend.domain.state_machine import StateMachine, Transition
from backend.security.permissions import Permission
from backend.services.communication_service.models import CommunicationStatus as S

SEND = Permission.SEND_COMMUNICATIONS.value

COMMUNICATION_STATE_MACHINE = StateMachine(
    name="communication",
    states=(S.PENDING, S.SENT, S.DELIVERED, S.OPENED, S.REPLIED, S.RECEIVED, S.FAILED),
    initial=S.PENDING,
    terminal=(S.REPLIED, S.RECEIVED, S.FAILED),
    transitions=(
        Transition(S.PENDING, S.SENT, required_permission=SEND),
        Transition(S.PENDING, S.FAILED, required_permission=SEND),
        Transition(S.PENDING, S.RECEIVED, required_permission=SEND),  # inbound record
        Transition(S.SENT, S.DELIVERED, required_permission=SEND),
        Transition(S.SENT, S.FAILED, required_permission=SEND),
        Transition(S.DELIVERED, S.OPENED, required_permission=SEND),
        Transition(S.OPENED, S.REPLIED, required_permission=SEND),
        Transition(S.DELIVERED, S.REPLIED, required_permission=SEND),
    ),
)
