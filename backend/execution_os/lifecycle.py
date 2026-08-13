"""Business execution lifecycle state machine (Parts 1, 2).

Reuses the Phase 2 `StateMachine` engine. Legal transitions only — an execution
can never jump illegally. Recovery re-queues in-flight executions (and emits a
recovered event) rather than being its own terminal state.
"""

from __future__ import annotations

from backend.domain.state_machine import StateMachine, Transition
from backend.execution_os.models import ExecutionStatus as S

_EDGES = [
    (S.CREATED, S.QUEUED),
    (S.CREATED, S.BLOCKED),
    (S.CREATED, S.WAITING_APPROVAL),
    (S.CREATED, S.CANCELLED),
    (S.BLOCKED, S.QUEUED),               # dependencies satisfied
    (S.BLOCKED, S.CANCELLED),
    (S.WAITING_APPROVAL, S.QUEUED),      # approved
    (S.WAITING_APPROVAL, S.CANCELLED),   # rejected
    (S.QUEUED, S.RUNNING),
    (S.QUEUED, S.PAUSED),
    (S.QUEUED, S.CANCELLED),
    (S.RUNNING, S.COMPLETED),
    (S.RUNNING, S.FAILED),
    (S.RUNNING, S.PAUSED),
    (S.RUNNING, S.RETRYING),
    (S.RUNNING, S.CANCELLED),
    (S.PAUSED, S.RUNNING),
    (S.PAUSED, S.QUEUED),
    (S.PAUSED, S.CANCELLED),
    (S.RETRYING, S.QUEUED),
    (S.RETRYING, S.RUNNING),
    (S.RETRYING, S.FAILED),
    (S.FAILED, S.RETRYING),
    (S.FAILED, S.ARCHIVED),
    (S.COMPLETED, S.ARCHIVED),
    (S.CANCELLED, S.ARCHIVED),
    # Recovery: re-queue interrupted executions.
    (S.RUNNING, S.QUEUED),
]

EXECUTION_STATE_MACHINE = StateMachine(
    name="business_execution",
    states=tuple(s.value for s in S),
    initial=S.CREATED.value,
    terminal=(S.ARCHIVED.value,),
    transitions=tuple(Transition(a.value, b.value) for a, b in _EDGES),
)
