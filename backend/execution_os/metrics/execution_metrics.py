"""Execution Metrics (Part 18).

Aggregates execution telemetry per workspace: average execution time, retry
count, success/failure rates, cost per execution, and counts per queue, per type,
and per status. Read-only and permission-gated; derived from the execution
repository so it never drifts from reality.
"""

from __future__ import annotations

from collections import Counter
from typing import Any

from backend.core.context import RequestContext
from backend.execution_os.models import ExecutionStatus
from backend.execution_os.repository import InMemoryExecutionOSRepository
from backend.security.permissions import Permission
from backend.services.permission_service import PermissionService


class ExecutionMetrics:
    def __init__(
        self, *, repository: InMemoryExecutionOSRepository, permissions: PermissionService
    ) -> None:
        self._repo = repository
        self._permissions = permissions

    def overview(self, ctx: RequestContext) -> dict[str, Any]:
        self._permissions.require(ctx, Permission.VIEW_EXECUTIONS.value)
        executions = self._repo.list(ctx)
        total = len(executions)
        if total == 0:
            return {
                "total": 0, "success_rate": 0.0, "failure_rate": 0.0,
                "avg_execution_ms": 0, "avg_retries": 0.0, "total_cost_usd": 0.0,
                "avg_cost_usd": 0.0, "by_status": {}, "by_queue": {}, "by_type": {},
            }

        completed = [e for e in executions if e.status == ExecutionStatus.COMPLETED]
        failed = [e for e in executions if e.status == ExecutionStatus.FAILED]
        finished = completed + failed
        total_cost = sum(e.execution_cost_usd for e in executions)
        exec_times = [e.execution_time_ms for e in completed if e.execution_time_ms]

        return {
            "total": total,
            "completed": len(completed),
            "failed": len(failed),
            "success_rate": round(len(completed) / max(1, len(finished)), 3),
            "failure_rate": round(len(failed) / max(1, len(finished)), 3),
            "avg_execution_ms": int(sum(exec_times) / len(exec_times)) if exec_times else 0,
            "avg_retries": round(sum(e.retry_count for e in executions) / total, 3),
            "total_cost_usd": round(total_cost, 4),
            "avg_cost_usd": round(total_cost / total, 6),
            "by_status": dict(Counter(e.status.value for e in executions)),
            "by_queue": dict(Counter(e.queue for e in executions)),
            "by_type": dict(Counter(e.execution_type for e in executions)),
        }
