"""Timeline entry model."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Optional


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


@dataclass
class TimelineEntry:
    id: str
    tenant_id: str
    workspace_id: str
    entity_type: str          # "lead", "deal", "company", ...
    entity_id: str
    event_type: str           # "created", "state_changed", "email.sent", ...
    timestamp: datetime = field(default_factory=_utcnow)
    actor: Optional[str] = None
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "entity_type": self.entity_type,
            "entity_id": self.entity_id,
            "event_type": self.event_type,
            "timestamp": self.timestamp.isoformat(),
            "actor": self.actor,
            "metadata": self.metadata,
        }
