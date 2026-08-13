"""Execution model + telemetry/cost/quality sub-objects (Parts 8, 12, 18)."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Optional

from backend.models.base import TenantScopedEntity


class ExecutionStatus(str, Enum):
    CREATED = "CREATED"
    QUEUED = "QUEUED"
    VALIDATING = "VALIDATING"
    WAITING = "WAITING"        # awaiting approval or an external signal
    RUNNING = "RUNNING"
    PAUSED = "PAUSED"
    RETRYING = "RETRYING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"
    TIMEOUT = "TIMEOUT"


@dataclass
class ResourceUsage:
    cpu_ms: int = 0
    memory_mb: int = 0
    gpu_ms: int = 0


@dataclass
class TokenUsage:
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0
    api_calls: int = 0


@dataclass
class Telemetry:
    queue_ms: int = 0
    context_ms: int = 0
    agent_ms: int = 0
    workflow_ms: int = 0
    tool_ms: int = 0
    total_ms: int = 0


@dataclass
class CostBreakdown:
    model_usd: float = 0.0
    tool_usd: float = 0.0
    video_usd: float = 0.0
    call_usd: float = 0.0
    storage_usd: float = 0.0
    embedding_usd: float = 0.0

    @property
    def total_usd(self) -> float:
        return round(
            self.model_usd + self.tool_usd + self.video_usd
            + self.call_usd + self.storage_usd + self.embedding_usd,
            6,
        )


@dataclass
class QualityAssessment:
    """Every AI output is scored before it is trusted (Part 12)."""

    confidence: float = 0.0
    completeness: float = 0.0
    source: str = "crewai"
    validation_status: str = "pending"   # pending | approved | rejected
    human_review_required: bool = False
    rejected: bool = False
    reasons: list[str] = field(default_factory=list)


@dataclass
class Execution(TenantScopedEntity):
    # --- routing / association ----------------------------------------------
    agent_id: Optional[str] = None
    agent_name: str = ""
    workflow_id: Optional[str] = None
    workflow_run_id: Optional[str] = None
    lead_id: Optional[str] = None
    company_id: Optional[str] = None
    campaign_id: Optional[str] = None
    deal_id: Optional[str] = None
    session_id: Optional[str] = None

    # --- scheduling ----------------------------------------------------------
    priority: int = 5
    queue: str = "default"
    worker: Optional[str] = None

    # --- lifecycle -----------------------------------------------------------
    status: ExecutionStatus = ExecutionStatus.CREATED
    started_at: Optional[datetime] = None
    finished_at: Optional[datetime] = None
    duration_ms: int = 0
    retries: int = 0
    error: Optional[str] = None

    # --- payloads ------------------------------------------------------------
    inputs: dict[str, Any] = field(default_factory=dict)
    result: Optional[dict[str, Any]] = None

    # --- measurement ---------------------------------------------------------
    resource_usage: ResourceUsage = field(default_factory=ResourceUsage)
    token_usage: TokenUsage = field(default_factory=TokenUsage)
    telemetry: Telemetry = field(default_factory=Telemetry)
    cost: CostBreakdown = field(default_factory=CostBreakdown)
    quality: QualityAssessment = field(default_factory=QualityAssessment)

    # --- approval ------------------------------------------------------------
    requires_approval: bool = False
    approved_by: Optional[str] = None
    approval_reason: Optional[str] = None

    def to_summary(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "agent_name": self.agent_name,
            "status": self.status.value,
            "workflow_id": self.workflow_id,
            "priority": self.priority,
            "queue": self.queue,
            "retries": self.retries,
            "duration_ms": self.duration_ms,
            "cost_usd": self.cost.total_usd,
            "tokens": self.token_usage.total_tokens,
            "confidence": self.quality.confidence,
            "created_at": self.created_at.isoformat(),
            "lead_id": self.lead_id,
            "requires_approval": self.requires_approval,
        }
