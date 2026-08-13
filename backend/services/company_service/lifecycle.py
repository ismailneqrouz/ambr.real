"""Company lifecycle state machine."""

from __future__ import annotations

from backend.domain.state_machine import StateMachine, Transition
from backend.security.permissions import Permission
from backend.services.company_service.models import CompanyStatus as S

EDIT = Permission.EDIT_COMPANIES.value

COMPANY_STATE_MACHINE = StateMachine(
    name="company",
    states=(S.NEW, S.ENRICHED, S.ACTIVE, S.ARCHIVED),
    initial=S.NEW,
    terminal=(S.ARCHIVED,),
    transitions=(
        Transition(S.NEW, S.ENRICHED, required_permission=EDIT, description="enrichment applied"),
        Transition(S.NEW, S.ACTIVE, required_permission=EDIT),
        Transition(S.ENRICHED, S.ACTIVE, required_permission=EDIT),
        Transition(S.NEW, S.ARCHIVED, required_permission=EDIT),
        Transition(S.ENRICHED, S.ARCHIVED, required_permission=EDIT),
        Transition(S.ACTIVE, S.ARCHIVED, required_permission=EDIT),
    ),
)
