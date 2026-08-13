"""Execution lifecycle state machine (Part 9).

Reuses the Phase 2 `StateMachine` engine — the same declarative lifecycle
machinery that governs leads and deals now governs AI executions. Transitions are
not permission-gated here (the gateway/registry own authorization); the machine
enforces *legal* movement so an execution can never jump, say, from COMPLETED
back to RUNNING.
"""

from __future__ import annotations

from backend.ai_control_plane.execution.models import ExecutionStatus as S
from backend.domain.state_machine import StateMachine, Transition

_EDGES = [
    (S.CREATED, S.QUEUED),
    (S.QUEUED, S.VALIDATING),
    (S.VALIDATING, S.WAITING),      # needs approval / external signal
    (S.VALIDATING, S.RUNNING),      # cleared to run
    (S.WAITING, S.RUNNING),         # approval granted / signal received
    (S.WAITING, S.CANCELLED),
    (S.RUNNING, S.PAUSED),
    (S.PAUSED, S.RUNNING),
    (S.RUNNING, S.RETRYING),
    (S.RETRYING, S.RUNNING),
    (S.RUNNING, S.COMPLETED),
    (S.RUNNING, S.FAILED),
    (S.RUNNING, S.TIMEOUT),
    (S.RETRYING, S.FAILED),
    (S.QUEUED, S.CANCELLED),
    (S.VALIDATING, S.CANCELLED),
    (S.RUNNING, S.CANCELLED),
    (S.PAUSED, S.CANCELLED),
    (S.FAILED, S.RETRYING),         # manual retry of a failed execution
]

EXECUTION_STATE_MACHINE = StateMachine(
    name="execution",
    states=tuple(s.value for s in S),
    initial=S.CREATED.value,
    terminal=(S.COMPLETED.value, S.CANCELLED.value),
    transitions=tuple(Transition(a.value, b.value) for a, b in _EDGES),
)
