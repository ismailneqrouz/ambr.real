"""Intelligence Cache (Part 14).

Version-aware, workspace-isolated TTL cache for assembled unified intelligence.
Keyed by `(tenant, workspace, subject_type, subject_id)`; invalidated by the
event bus whenever any intelligence for the subject changes, so a cached bundle
is never stale after a write. Same event-invalidation pattern as the Phase 3
context cache, kept separate because it caches a different shape.
"""

from __future__ import annotations

import threading
import time
from dataclasses import dataclass
from typing import Any, Optional

from backend.events.bus import EventBus
from backend.models import Event


@dataclass
class _Entry:
    value: dict[str, Any]
    expires_at: float


class IntelligenceCache:
    def __init__(self, *, ttl_seconds: int = 45) -> None:
        self._ttl = ttl_seconds
        self._lock = threading.RLock()
        self._entries: dict[str, _Entry] = {}

    @staticmethod
    def _key(tenant: str, workspace: str, subject_type: str, subject_id: str) -> str:
        return f"{tenant}:{workspace}:{subject_type}:{subject_id}"

    def get(self, tenant: str, workspace: str, subject_type: str, subject_id: str) -> Optional[dict[str, Any]]:
        key = self._key(tenant, workspace, subject_type, subject_id)
        with self._lock:
            entry = self._entries.get(key)
            if not entry:
                return None
            if entry.expires_at < time.time():
                self._entries.pop(key, None)
                return None
            return entry.value

    def set(self, tenant: str, workspace: str, subject_type: str, subject_id: str, value: dict[str, Any]) -> None:
        key = self._key(tenant, workspace, subject_type, subject_id)
        with self._lock:
            self._entries[key] = _Entry(value=value, expires_at=time.time() + self._ttl)

    def invalidate(self, tenant: str, workspace: str, subject_type: str, subject_id: str) -> None:
        with self._lock:
            self._entries.pop(self._key(tenant, workspace, subject_type, subject_id), None)

    def attach_to_bus(self, bus: EventBus) -> None:
        bus.subscribe("*", self._on_event)

    def _on_event(self, event: Event) -> None:
        # Only react to intelligence writes carrying a subject; ignore our own
        # "research completed"/read events to avoid churn.
        if not event.event_type.startswith("intel."):
            return
        subject_type = event.payload.get("subject_type")
        subject_id = event.payload.get("subject_id")
        if subject_type and subject_id and event.tenant_id and event.workspace_id:
            self.invalidate(event.tenant_id, event.workspace_id, subject_type, subject_id)
