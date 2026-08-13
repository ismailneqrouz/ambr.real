"""Dependency Engine (Part 7).

Decides whether an execution's prerequisites are satisfied. Supports sequential
and parallel dependencies (an execution's `depends_on` list is the set that must
all reach a satisfying terminal state), plus optional dependencies that don't
block. A dependency is "satisfied" when the referenced execution is COMPLETED (or
ARCHIVED after completion); a dependency that FAILED/CANCELLED blocks permanently
and surfaces as a hard block.
"""

from __future__ import annotations

from dataclasses import dataclass

from backend.core.context import RequestContext
from backend.execution_os.models import BusinessExecution, ExecutionStatus
from backend.execution_os.repository import InMemoryExecutionOSRepository

_SATISFIED = {ExecutionStatus.COMPLETED, ExecutionStatus.ARCHIVED}
_DEAD = {ExecutionStatus.FAILED, ExecutionStatus.CANCELLED}


@dataclass
class DependencyState:
    ready: bool
    blocked: bool           # a dependency died — will never be ready
    pending: list[str]      # dependency ids still in flight


class DependencyEngine:
    def __init__(self, *, repository: InMemoryExecutionOSRepository) -> None:
        self._repo = repository

    def evaluate(self, ctx: RequestContext, execution: BusinessExecution) -> DependencyState:
        if not execution.depends_on:
            return DependencyState(ready=True, blocked=False, pending=[])

        pending: list[str] = []
        blocked = False
        for dep_id in execution.depends_on:
            dep = self._repo.find_by_id(dep_id, ctx)
            if dep is None:
                # Unknown dependency — treat as still pending (may be created later).
                pending.append(dep_id)
                continue
            if dep.status in _SATISFIED:
                continue
            if dep.status in _DEAD:
                blocked = True
            else:
                pending.append(dep_id)

        return DependencyState(ready=not pending and not blocked, blocked=blocked, pending=pending)

    def dependents_of(self, ctx: RequestContext, execution_id: str) -> list[BusinessExecution]:
        """Executions that list `execution_id` as a dependency (to unblock on completion)."""
        return self._repo.list(ctx, predicate=lambda e: execution_id in e.depends_on)
