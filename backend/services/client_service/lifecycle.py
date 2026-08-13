"""Client lifecycle state machine."""

from __future__ import annotations

from backend.domain.state_machine import StateMachine, Transition
from backend.security.permissions import Permission
from backend.services.client_service.models import ClientStatus as S

EDIT = Permission.EDIT_CLIENTS.value

CLIENT_STATE_MACHINE = StateMachine(
    name="client",
    states=(S.PROSPECT, S.QUALIFIED, S.CUSTOMER, S.ACTIVE, S.INACTIVE),
    initial=S.PROSPECT,
    transitions=(
        Transition(S.PROSPECT, S.QUALIFIED, required_permission=EDIT),
        Transition(S.QUALIFIED, S.CUSTOMER, required_permission=EDIT),
        Transition(S.CUSTOMER, S.ACTIVE, required_permission=EDIT),
        Transition(S.ACTIVE, S.INACTIVE, required_permission=EDIT),
        Transition(S.INACTIVE, S.ACTIVE, required_permission=EDIT),
        Transition(S.QUALIFIED, S.INACTIVE, required_permission=EDIT),
        Transition(S.PROSPECT, S.INACTIVE, required_permission=EDIT),
    ),
)
