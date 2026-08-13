"""Queue Service (Part 9).

Separate named queues (AI, communication, video, CRM, analytics, import,
notification, knowledge, memory, approval, default). Each queue tracks live
counts per status. The service maps an execution_type to its queue and exposes
per-queue snapshots for the live queue dashboard. Counts are derived from the
execution repository so they never drift from reality.
"""

from __future__ import annotations

from collections import Counter
from typing import Any

from backend.core.context import RequestContext
from backend.execution_os.models import BusinessExecution, ExecutionStatus
from backend.execution_os.repository import InMemoryExecutionOSRepository

QUEUES = [
    "ai", "communication", "video", "crm", "analytics",
    "import", "notification", "knowledge", "memory", "approval", "default",
]

# Route an execution_type prefix to a queue.
_TYPE_QUEUE = {
    "ai": "ai",
    "agent": "ai",
    "communication": "communication",
    "email": "communication",
    "call": "communication",
    "video": "video",
    "crm": "crm",
    "lead": "crm",
    "deal": "crm",
    "company": "crm",
    "contact": "crm",
    "analytics": "analytics",
    "import": "import",
    "notification": "notification",
    "knowledge": "knowledge",
    "memory": "memory",
    "approval": "approval",
}


class QueueService:
    def __init__(self, *, repository: InMemoryExecutionOSRepository) -> None:
        self._repo = repository

    @staticmethod
    def route(execution_type: str) -> str:
        prefix = execution_type.split(".", 1)[0]
        return _TYPE_QUEUE.get(prefix, "default")

    def snapshot(self, ctx: RequestContext, queue: str) -> dict[str, Any]:
        items = self._repo.list(ctx, predicate=lambda e: e.queue == queue)
        by_status = Counter(e.status.value for e in items)
        return {
            "queue": queue,
            "pending": by_status.get(ExecutionStatus.QUEUED.value, 0),
            "running": by_status.get(ExecutionStatus.RUNNING.value, 0),
            "waiting": by_status.get(ExecutionStatus.WAITING_APPROVAL.value, 0)
            + by_status.get(ExecutionStatus.BLOCKED.value, 0),
            "retrying": by_status.get(ExecutionStatus.RETRYING.value, 0),
            "failed": by_status.get(ExecutionStatus.FAILED.value, 0),
            "completed": by_status.get(ExecutionStatus.COMPLETED.value, 0),
            "total": len(items),
        }

    def all_snapshots(self, ctx: RequestContext) -> list[dict[str, Any]]:
        return [self.snapshot(ctx, q) for q in QUEUES]

    def next_batch(self, ctx: RequestContext, queue: str, *, limit: int = 10) -> list[BusinessExecution]:
        """Highest-priority queued executions for a queue (priority, then age)."""
        queued = self._repo.list(
            ctx, predicate=lambda e: e.queue == queue and e.status == ExecutionStatus.QUEUED
        )
        queued.sort(key=lambda e: (e.priority_score, e.created_at))
        return queued[:limit]
