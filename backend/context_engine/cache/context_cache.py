"""Context Cache.

Assembling grounded context touches several services; caching it per
(tenant, workspace, entity) with a short TTL avoids rebuilding on every AI call.
The cache subscribes to the event bus and invalidates an entity's entry whenever
that entity changes (e.g. `lead.updated`, `lead.state_changed`), so a cached
context is never stale after a write. Keys are fully scoped, so one tenant can
never read another's cached context.

Foundation phase: in-process dict with per-entry expiry. Swaps for Redis behind
the same get/set/invalidate surface.
"""

from __future__ import annotations

import threading
import time
from dataclasses import dataclass
from typing import Any, Optional

from backend.core.logging import get_logger
from backend.events.bus import EventBus
from backend.models import Event

logger = get_logger("ambr.context.cache")


@dataclass
class _Entry:
    value: dict[str, Any]
    expires_at: float


class ContextCache:
    def __init__(self, *, ttl_seconds: int = 60) -> None:
        self._ttl = ttl_seconds
        self._lock = threading.RLock()
        self._entries: dict[str, _Entry] = {}

    @staticmethod
    def _key(tenant_id: str, workspace_id: str, entity_type: str, entity_id: str) -> str:
        return f"{tenant_id}:{workspace_id}:{entity_type}:{entity_id}"

    def get(self, tenant_id: str, workspace_id: str, entity_type: str, entity_id: str) -> Optional[dict[str, Any]]:
        key = self._key(tenant_id, workspace_id, entity_type, entity_id)
        with self._lock:
            entry = self._entries.get(key)
            if not entry:
                return None
            if entry.expires_at < time.time():
                self._entries.pop(key, None)
                return None
            return entry.value

    def set(self, tenant_id: str, workspace_id: str, entity_type: str, entity_id: str, value: dict[str, Any]) -> None:
        key = self._key(tenant_id, workspace_id, entity_type, entity_id)
        with self._lock:
            self._entries[key] = _Entry(value=value, expires_at=time.time() + self._ttl)

    def invalidate(self, tenant_id: str, workspace_id: str, entity_type: str, entity_id: str) -> None:
        key = self._key(tenant_id, workspace_id, entity_type, entity_id)
        with self._lock:
            self._entries.pop(key, None)

    # --- event-driven invalidation -------------------------------------------

    def attach_to_bus(self, bus: EventBus) -> None:
        bus.subscribe("*", self._on_event)

    def _on_event(self, event: Event) -> None:
        # Invalidate whenever a business entity referenced by a cached context
        # changes. Domain events carry the entity id + type in their payload.
        # Ignore the engine's own `context.*` events (they would self-invalidate
        # the entry we just cached).
        if event.event_type.startswith("context."):
            return
        entity_type = event.payload.get("entity_type")
        entity_id = event.payload.get("id")
        if entity_type and entity_id and event.tenant_id and event.workspace_id:
            self.invalidate(event.tenant_id, event.workspace_id, entity_type, entity_id)
