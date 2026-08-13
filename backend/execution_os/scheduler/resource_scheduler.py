"""Resource Scheduler (Part 10).

Governs execution resources: concurrent executions per workspace and per queue,
throttling admission when capacity is reached. Ceilings come from the
ConfigurationService so they are tunable per tenant. Publishes `resource.warning`
when utilization crosses a threshold. Foundation phase tracks in-memory counters;
the same surface fronts a Redis/worker-pool implementation later.
"""

from __future__ import annotations

import threading
from collections import defaultdict
from dataclasses import dataclass

from backend.core.context import RequestContext
from backend.execution_os.events import ExecutionOSEvents
from backend.services.configuration_service import ConfigurationService
from backend.services.event_service import EventService


@dataclass
class ResourceSnapshot:
    running: int
    max_concurrency: int
    capacity_used: float
    throttled: bool
    per_queue: dict[str, int]


class ResourceScheduler:
    def __init__(self, *, config: ConfigurationService, events: EventService) -> None:
        self._config = config
        self._events = events
        self._lock = threading.RLock()
        self._running: dict[tuple[str, str], int] = defaultdict(int)
        self._per_queue: dict[tuple[str, str, str], int] = defaultdict(int)

    def _key(self, ctx: RequestContext) -> tuple[str, str]:
        return (ctx.require_tenant(), ctx.require_workspace())

    def max_concurrency(self, ctx: RequestContext) -> int:
        return int(self._config.get(ctx, "automation.max_concurrent_workflows", 25))

    def can_admit(self, ctx: RequestContext) -> bool:
        with self._lock:
            return self._running[self._key(ctx)] < self.max_concurrency(ctx)

    def acquire(self, ctx: RequestContext, queue: str) -> None:
        key = self._key(ctx)
        with self._lock:
            self._running[key] += 1
            self._per_queue[(key[0], key[1], queue)] += 1
            used = self._running[key] / max(1, self.max_concurrency(ctx))
        if used >= 0.8:
            self._events.publish(
                ctx, ExecutionOSEvents.RESOURCE_WARNING,
                {"capacity_used": round(used, 2), "running": self._running[key]},
            )

    def release(self, ctx: RequestContext, queue: str) -> None:
        key = self._key(ctx)
        with self._lock:
            if self._running[key] > 0:
                self._running[key] -= 1
            qk = (key[0], key[1], queue)
            if self._per_queue[qk] > 0:
                self._per_queue[qk] -= 1

    def snapshot(self, ctx: RequestContext) -> ResourceSnapshot:
        key = self._key(ctx)
        with self._lock:
            running = self._running[key]
            per_queue = {q: c for (t, w, q), c in self._per_queue.items() if (t, w) == key and c > 0}
        cap = self.max_concurrency(ctx)
        return ResourceSnapshot(
            running=running, max_concurrency=cap, capacity_used=round(running / max(1, cap), 3),
            throttled=running >= cap, per_queue=per_queue,
        )
