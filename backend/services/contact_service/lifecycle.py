"""Contact lifecycle state machine."""

from __future__ import annotations

from backend.domain.state_machine import StateMachine, Transition
from backend.security.permissions import Permission
from backend.services.contact_service.models import ContactStatus as S

EDIT = Permission.EDIT_CONTACTS.value

CONTACT_STATE_MACHINE = StateMachine(
    name="contact",
    states=(S.UNKNOWN, S.IDENTIFIED, S.CONNECTED, S.ENGAGED, S.CUSTOMER),
    initial=S.UNKNOWN,
    transitions=(
        Transition(S.UNKNOWN, S.IDENTIFIED, required_permission=EDIT),
        Transition(S.IDENTIFIED, S.CONNECTED, required_permission=EDIT),
        Transition(S.CONNECTED, S.ENGAGED, required_permission=EDIT),
        Transition(S.ENGAGED, S.CUSTOMER, required_permission=EDIT),
        # Allow demotion / correction along the chain.
        Transition(S.ENGAGED, S.CONNECTED, required_permission=EDIT),
        Transition(S.CONNECTED, S.IDENTIFIED, required_permission=EDIT),
    ),
)
