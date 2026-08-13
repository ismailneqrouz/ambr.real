"""Health Monitor (Part 16).

Tracks the liveness of every external dependency the control plane relies on
(CrewAI, Temporal, model providers, comms tools, datastores, the internal SDK).
Each dependency reports one of four states. Health changes publish an event so
the frontend health dashboard and any alerting react immediately.

Foundation phase: states are registered/updated in-process (a real deployment
drives them from probes). Health is a platform-level (tenant-agnostic) view.
"""

from __future__ import annotations

import threading
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Optional

from backend.ai_control_plane.events import ControlPlaneEvents
from backend.core.context import RequestContext
from backend.security.permissions import Permission
from backend.services.event_service import EventService
from backend.services.permission_service import PermissionService


class HealthState(str, Enum):
    HEALTHY = "healthy"
    WARNING = "warning"
    CRITICAL = "critical"
    OFFLINE = "offline"


_DEPENDENCIES = [
    "crewai", "temporal", "openai", "anthropic", "gemini", "twilio", "retell",
    "playwright", "redis", "neo4j", "postgres", "vector_db", "internal_sdk",
]


@dataclass
class _Dep:
    name: str
    state: HealthState = HealthState.HEALTHY
    latency_ms: int = 0
    updated_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    detail: str = ""


class HealthMonitor:
    def __init__(self, *, permissions: PermissionService, events: EventService) -> None:
        self._permissions = permissions
        self._events = events
        self._lock = threading.RLock()
        self._deps: dict[str, _Dep] = {name: _Dep(name=name) for name in _DEPENDENCIES}

    def report(
        self,
        ctx: Optional[RequestContext],
        *,
        dependency: str,
        state: HealthState,
        latency_ms: int = 0,
        detail: str = "",
    ) -> None:
        with self._lock:
            dep = self._deps.setdefault(dependency, _Dep(name=dependency))
            previous = dep.state
            dep.state = state
            dep.latency_ms = latency_ms
            dep.detail = detail
            dep.updated_at = datetime.now(timezone.utc)
        if ctx is not None and previous != state:
            self._events.publish(
                ctx, ControlPlaneEvents.HEALTH_CHANGED,
                {"dependency": dependency, "from": previous.value, "to": state.value},
            )

    def overview(self, ctx: RequestContext) -> dict:
        self._permissions.require(ctx, Permission.VIEW_HEALTH.value)
        with self._lock:
            deps = [
                {
                    "name": d.name, "state": d.state.value, "latency_ms": d.latency_ms,
                    "detail": d.detail, "updated_at": d.updated_at.isoformat(),
                }
                for d in self._deps.values()
            ]
        worst = self._worst_state()
        return {"overall": worst.value, "dependencies": deps}

    def _worst_state(self) -> HealthState:
        order = [HealthState.HEALTHY, HealthState.WARNING, HealthState.CRITICAL, HealthState.OFFLINE]
        worst = HealthState.HEALTHY
        with self._lock:
            for dep in self._deps.values():
                if order.index(dep.state) > order.index(worst):
                    worst = dep.state
        return worst
