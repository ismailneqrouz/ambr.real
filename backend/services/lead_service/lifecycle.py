"""Lead lifecycle state machine.

The canonical sales funnel. Forward progression is the norm; LOST is reachable
from any active stage (a lead can drop at any point). WON and LOST are terminal.
"""

from __future__ import annotations

from backend.domain.state_machine import StateMachine, Transition
from backend.security.permissions import Permission
from backend.services.lead_service.models import LeadStatus as S

EDIT = Permission.EDIT_LEADS.value

_FORWARD = [
    (S.NEW, S.ENRICHED),
    (S.ENRICHED, S.QUALIFIED),
    (S.NEW, S.QUALIFIED),          # allow skipping enrichment
    (S.QUALIFIED, S.CONTACTED),
    (S.CONTACTED, S.ENGAGED),
    (S.ENGAGED, S.MEETING),
    (S.MEETING, S.PROPOSAL),
    (S.PROPOSAL, S.NEGOTIATION),
    (S.NEGOTIATION, S.WON),
]

# Any active (non-terminal) stage can be lost.
_ACTIVE = (S.NEW, S.ENRICHED, S.QUALIFIED, S.CONTACTED, S.ENGAGED, S.MEETING, S.PROPOSAL, S.NEGOTIATION)

LEAD_STATE_MACHINE = StateMachine(
    name="lead",
    states=(S.NEW, S.ENRICHED, S.QUALIFIED, S.CONTACTED, S.ENGAGED, S.MEETING,
            S.PROPOSAL, S.NEGOTIATION, S.WON, S.LOST),
    initial=S.NEW,
    terminal=(S.WON, S.LOST),
    transitions=tuple(
        [Transition(src, dst, required_permission=EDIT) for src, dst in _FORWARD]
        + [Transition(src, S.LOST, required_permission=EDIT) for src in _ACTIVE]
    ),
)
