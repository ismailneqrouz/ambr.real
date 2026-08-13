"""Session model — an isolated, temporary interaction context.

Sessions back AI conversations, frontend activity, agent-execution tracking, and
transient workflows. Critically, a session holds `temporary_context`, which is
scratch memory that MUST NOT silently become permanent memory. Promotion to the
Memory Foundation is always an explicit, audited operation (a future service),
never an implicit side effect of a session ending.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Optional

from backend.models.base import TenantScopedEntity


class SessionStatus(str, Enum):
    ACTIVE = "active"
    IDLE = "idle"
    EXPIRED = "expired"
    CLOSED = "closed"


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


@dataclass
class Session(TenantScopedEntity):
    user_id: Optional[str] = None
    status: SessionStatus = SessionStatus.ACTIVE
    last_activity: datetime = field(default_factory=_utcnow)
    # Scratch space for the life of the session only. Never auto-persisted to
    # the Memory Foundation. See module docstring.
    temporary_context: dict[str, Any] = field(default_factory=dict)
    # What kind of session this is: "web" | "conversation" | "agent_execution".
    kind: str = "web"

    def record_activity(self) -> None:
        self.last_activity = _utcnow()
        if self.status == SessionStatus.IDLE:
            self.status = SessionStatus.ACTIVE

    def is_expired(self, idle_ttl_seconds: int, now: Optional[datetime] = None) -> bool:
        now = now or _utcnow()
        age = (now - self.last_activity).total_seconds()
        return age > idle_ttl_seconds
