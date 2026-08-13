"""Task lifecycle state machine."""

from __future__ import annotations

from backend.domain.state_machine import StateMachine, Transition
from backend.security.permissions import Permission
from backend.services.task_service.models import TaskStatus as S

EDIT = Permission.EDIT_TASKS.value

TASK_STATE_MACHINE = StateMachine(
    name="task",
    states=(S.TODO, S.IN_PROGRESS, S.COMPLETED, S.FAILED),
    initial=S.TODO,
    terminal=(S.COMPLETED, S.FAILED),
    transitions=(
        Transition(S.TODO, S.IN_PROGRESS, required_permission=EDIT),
        Transition(S.IN_PROGRESS, S.COMPLETED, required_permission=EDIT),
        Transition(S.IN_PROGRESS, S.FAILED, required_permission=EDIT),
        Transition(S.TODO, S.COMPLETED, required_permission=EDIT),
        Transition(S.TODO, S.FAILED, required_permission=EDIT),
    ),
)
