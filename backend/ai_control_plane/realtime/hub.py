"""Realtime Hub (Part 19).

Pushes control-plane events to the frontend over WebSockets so the UI updates
immediately instead of polling. The hub subscribes to the event bus for `ai.*`
events and fans each one out to the WebSocket connections scoped to the same
(tenant, workspace).

Bridging sync → async: the event bus dispatches handlers synchronously (possibly
off the event loop thread), so the hub schedules each delivery onto the
connection's own loop via `call_soon_threadsafe`. Isolation is preserved — a
connection only ever receives events for its own tenant and workspace.
"""

from __future__ import annotations

import asyncio
import threading
from dataclasses import dataclass, field
from typing import Any

from backend.core.logging import get_logger
from backend.events.bus import EventBus
from backend.models import Event

logger = get_logger("ambr.ai.realtime")


@dataclass
class _Connection:
    tenant_id: str
    workspace_id: str
    queue: "asyncio.Queue[dict[str, Any]]"
    loop: asyncio.AbstractEventLoop
    id: int = field(default_factory=lambda: _next_id())


_counter_lock = threading.Lock()
_counter = 0


def _next_id() -> int:
    global _counter
    with _counter_lock:
        _counter += 1
        return _counter


class RealtimeHub:
    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._connections: list[_Connection] = []

    def attach_to_bus(self, bus: EventBus) -> None:
        """Subscribe to all events; forward control-plane (`ai.`) ones."""
        bus.subscribe("*", self._on_event)

    # --- connection management (called from the async WS endpoint) -----------

    def register(self, *, tenant_id: str, workspace_id: str) -> _Connection:
        conn = _Connection(
            tenant_id=tenant_id,
            workspace_id=workspace_id,
            queue=asyncio.Queue(),
            loop=asyncio.get_running_loop(),
        )
        with self._lock:
            self._connections.append(conn)
        return conn

    def unregister(self, conn: _Connection) -> None:
        with self._lock:
            if conn in self._connections:
                self._connections.remove(conn)

    # --- fan-out (called from the sync event-bus handler) --------------------

    # Event prefixes forwarded to the frontend (Phase 4 AI + Phase 5 Execution OS).
    _FORWARDED_PREFIXES = (
        "ai.", "execution.", "automation.", "approval.",
        "notification.", "human_task.", "queue.", "resource.",
    )

    def _on_event(self, event: Event) -> None:
        if not event.event_type.startswith(self._FORWARDED_PREFIXES):
            return
        message = {
            "type": event.event_type,
            "tenant_id": event.tenant_id,
            "workspace_id": event.workspace_id,
            "actor": event.actor,
            "timestamp": event.timestamp.isoformat(),
            "payload": event.payload,
        }
        with self._lock:
            targets = [
                c for c in self._connections
                if c.tenant_id == event.tenant_id and c.workspace_id == event.workspace_id
            ]
        for conn in targets:
            try:
                conn.loop.call_soon_threadsafe(conn.queue.put_nowait, message)
            except RuntimeError:
                # Loop closed / connection gone; will be cleaned up on disconnect.
                logger.debug("dropped realtime message for closed connection %s", conn.id)

    def connection_count(self) -> int:
        with self._lock:
            return len(self._connections)
