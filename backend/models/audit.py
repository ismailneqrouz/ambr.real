"""Audit record model — the immutable "who did what, when, where" log.

Distinct from Events: Events drive the system (they are consumed by workers and
downstream services); AuditRecords are a compliance-grade, human-readable trail
capturing before/after values and a reason. Both are produced for sensitive
actions, but they serve different readers.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Optional


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


@dataclass
class AuditRecord:
    id: str
    action: str            # what: "permission.changed", "campaign.launched"...
    actor_id: Optional[str]  # who
    timestamp: datetime = field(default_factory=_utcnow)  # when
    tenant_id: Optional[str] = None  # where (tenant)
    workspace_id: Optional[str] = None  # where (workspace)
    target_type: Optional[str] = None  # what kind of object was affected
    target_id: Optional[str] = None
    old_value: Optional[Any] = None
    new_value: Optional[Any] = None
    reason: Optional[str] = None
    request_id: Optional[str] = None
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "action": self.action,
            "actor_id": self.actor_id,
            "timestamp": self.timestamp.isoformat(),
            "tenant_id": self.tenant_id,
            "workspace_id": self.workspace_id,
            "target_type": self.target_type,
            "target_id": self.target_id,
            "old_value": self.old_value,
            "new_value": self.new_value,
            "reason": self.reason,
            "request_id": self.request_id,
            "metadata": self.metadata,
        }
