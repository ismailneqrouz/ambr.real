"""Event model — the unit of the AMBR event backbone.

Every meaningful state change becomes an Event. Events are immutable facts about
the past ("LeadCreated"), tenant/workspace-scoped, and carry the actor that
caused them. They are published through the event-bus abstraction and can be
fanned out to Kafka / RabbitMQ / Redis Streams without any producer changes.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Optional


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


@dataclass
class Event:
    event_id: str
    event_type: str  # e.g. "lead.created" — see backend.events.types
    timestamp: datetime = field(default_factory=_utcnow)
    tenant_id: Optional[str] = None
    workspace_id: Optional[str] = None
    organization_id: Optional[str] = None
    # The actor (user/service/agent id) responsible for the event.
    actor: Optional[str] = None
    # Correlation back to the originating request.
    request_id: Optional[str] = None
    payload: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "event_id": self.event_id,
            "event_type": self.event_type,
            "timestamp": self.timestamp.isoformat(),
            "tenant_id": self.tenant_id,
            "workspace_id": self.workspace_id,
            "organization_id": self.organization_id,
            "actor": self.actor,
            "request_id": self.request_id,
            "payload": self.payload,
        }
