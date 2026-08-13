"""Deal lifecycle state machine."""

from __future__ import annotations

from backend.domain.state_machine import StateMachine, Transition
from backend.security.permissions import Permission
from backend.services.deal_service.models import DealStage as S

EDIT = Permission.EDIT_DEALS.value

_FORWARD = [
    (S.DISCOVERY, S.QUALIFICATION),
    (S.QUALIFICATION, S.MEETING),
    (S.MEETING, S.PROPOSAL),
    (S.PROPOSAL, S.NEGOTIATION),
    (S.NEGOTIATION, S.CLOSED_WON),
]
_ACTIVE = (S.DISCOVERY, S.QUALIFICATION, S.MEETING, S.PROPOSAL, S.NEGOTIATION)

DEAL_STATE_MACHINE = StateMachine(
    name="deal",
    states=(S.DISCOVERY, S.QUALIFICATION, S.MEETING, S.PROPOSAL, S.NEGOTIATION,
            S.CLOSED_WON, S.CLOSED_LOST),
    initial=S.DISCOVERY,
    terminal=(S.CLOSED_WON, S.CLOSED_LOST),
    transitions=tuple(
        [Transition(a, b, required_permission=EDIT) for a, b in _FORWARD]
        + [Transition(s, S.CLOSED_LOST, required_permission=EDIT) for s in _ACTIVE]
    ),
)
