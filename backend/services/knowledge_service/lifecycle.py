"""Knowledge document lifecycle state machine."""

from __future__ import annotations

from backend.domain.state_machine import StateMachine, Transition
from backend.security.permissions import Permission
from backend.services.knowledge_service.models import KnowledgeStatus as S

EDIT = Permission.EDIT_KNOWLEDGE.value

KNOWLEDGE_STATE_MACHINE = StateMachine(
    name="knowledge",
    states=(S.DRAFT, S.PUBLISHED, S.ARCHIVED),
    initial=S.DRAFT,
    transitions=(
        Transition(S.DRAFT, S.PUBLISHED, required_permission=EDIT),
        Transition(S.PUBLISHED, S.ARCHIVED, required_permission=EDIT),
        Transition(S.ARCHIVED, S.PUBLISHED, required_permission=EDIT),
        Transition(S.DRAFT, S.ARCHIVED, required_permission=EDIT),
    ),
)
