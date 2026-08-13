"""Universal Execution model (Part 2).

`BusinessExecution` is the base for every operation inside AMBR. It extends the
Phase 1 `TenantScopedEntity` (tenant/workspace/org/created_by/timestamps) and adds
the execution fields: type, target entity, priority, queue, status, progress,
references to workflow/context/approval, timing, cost, retries, dependencies, and
an idempotency key + optimistic `version` for safe concurrent updates.

It is deliberately transport-agnostic and storage-agnostic — the base for import,
enrichment, campaign, proposal, approval, CRM-update, notification, and every
future kind of execution.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Optional

from backend.models.base import TenantScopedEntity


class ExecutionStatus(str, Enum):
    CREATED = "CREATED"
    QUEUED = "QUEUED"
    BLOCKED = "BLOCKED"                 # waiting on dependencies
    WAITING_APPROVAL = "WAITING_APPROVAL"
    RUNNING = "RUNNING"
    PAUSED = "PAUSED"
    RETRYING = "RETRYING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"
    ARCHIVED = "ARCHIVED"


class ExecutionPriority(str, Enum):
    CRITICAL = "critical"
    HIGH = "high"
    NORMAL = "normal"
    LOW = "low"
    BACKGROUND = "background"


# Priority ordering for the queue (lower rank = runs first).
PRIORITY_RANK = {
    ExecutionPriority.CRITICAL: 0,
    ExecutionPriority.HIGH: 1,
    ExecutionPriority.NORMAL: 2,
    ExecutionPriority.LOW: 3,
    ExecutionPriority.BACKGROUND: 4,
}


class TriggerType(str, Enum):
    MANUAL = "manual"
    SCHEDULED = "scheduled"
    EVENT = "event"
    API = "api"
    WEBHOOK = "webhook"
    AUTOMATION = "automation"


@dataclass
class BusinessExecution(TenantScopedEntity):
    execution_type: str = "generic"           # maps to a registered handler
    entity_type: Optional[str] = None         # "lead" | "deal" | "campaign" | ...
    entity_id: Optional[str] = None
    session_id: Optional[str] = None

    trigger: TriggerType = TriggerType.MANUAL
    priority: ExecutionPriority = ExecutionPriority.NORMAL
    priority_score: int = 0                   # computed by the PriorityEngine
    queue: str = "default"
    status: ExecutionStatus = ExecutionStatus.CREATED
    progress: float = 0.0                     # 0.0–1.0

    # References into other subsystems.
    workflow_reference: Optional[str] = None  # Temporal workflow id (via Phase 4)
    ai_execution_id: Optional[str] = None     # Phase 4 AI execution id
    context_reference: Optional[str] = None   # context version / grounding id
    approval_reference: Optional[str] = None
    automation_id: Optional[str] = None

    # Scheduling + dependencies.
    scheduled_for: Optional[datetime] = None
    depends_on: list[str] = field(default_factory=list)   # execution ids that must complete first

    # Payload + outcome.
    inputs: dict[str, Any] = field(default_factory=dict)
    result: Optional[dict[str, Any]] = None
    error: Optional[str] = None

    # Timing + cost + retries.
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    execution_time_ms: int = 0
    execution_cost_usd: float = 0.0
    retry_count: int = 0
    max_retries: int = 3

    # Concurrency + idempotency.
    version: int = 1
    idempotency_key: Optional[str] = None

    def bump_version(self) -> None:
        self.version += 1
        self.touch()

    def to_summary(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "execution_type": self.execution_type,
            "entity_type": self.entity_type,
            "entity_id": self.entity_id,
            "trigger": self.trigger.value,
            "priority": self.priority.value,
            "queue": self.queue,
            "status": self.status.value,
            "progress": self.progress,
            "retry_count": self.retry_count,
            "execution_time_ms": self.execution_time_ms,
            "execution_cost_usd": round(self.execution_cost_usd, 6),
            "depends_on": self.depends_on,
            "workflow_reference": self.workflow_reference,
            "ai_execution_id": self.ai_execution_id,
            "created_at": self.created_at.isoformat(),
            "created_by": self.created_by,
            "version": self.version,
        }
