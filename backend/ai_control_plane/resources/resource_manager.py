"""Resource Manager.

Monitors capacity — running workflows, concurrency, queue length — and throttles
execution when limits are reached. In the foundation phase it tracks in-memory
concurrency per (tenant, workspace) and exposes a snapshot for the queue monitor.
The concurrency ceiling comes from the ConfigurationService so it is tunable per
tenant without a redeploy.
"""

from __future__ import annotations

import threading
from collections import defaultdict
from dataclasses import dataclass

from backend.core.context import RequestContext
from backend.services.configuration_service import ConfigurationService


@dataclass
class ResourceSnapshot:
    running: int
    queued: int
    max_concurrency: int
    capacity_used: float          # 0.0–1.0
    throttled: bool


class ResourceManager:
    def __init__(self, *, config: ConfigurationService) -> None:
        self._config = config
        self._lock = threading.RLock()
        self._running: dict[tuple[str, str], int] = defaultdict(int)
        self._queued: dict[tuple[str, str], int] = defaultdict(int)

    def _key(self, ctx: RequestContext) -> tuple[str, str]:
        return (ctx.require_tenant(), ctx.require_workspace())

    def max_concurrency(self, ctx: RequestContext) -> int:
        return int(self._config.get(ctx, "automation.max_concurrent_workflows", 25))

    def can_admit(self, ctx: RequestContext) -> bool:
        with self._lock:
            return self._running[self._key(ctx)] < self.max_concurrency(ctx)

    def acquire(self, ctx: RequestContext) -> None:
        with self._lock:
            self._running[self._key(ctx)] += 1

    def release(self, ctx: RequestContext) -> None:
        with self._lock:
            key = self._key(ctx)
            if self._running[key] > 0:
                self._running[key] -= 1

    def enqueue(self, ctx: RequestContext) -> None:
        with self._lock:
            self._queued[self._key(ctx)] += 1

    def dequeue(self, ctx: RequestContext) -> None:
        with self._lock:
            key = self._key(ctx)
            if self._queued[key] > 0:
                self._queued[key] -= 1

    def snapshot(self, ctx: RequestContext) -> ResourceSnapshot:
        with self._lock:
            key = self._key(ctx)
            running = self._running[key]
            queued = self._queued[key]
        cap = self.max_concurrency(ctx)
        used = running / cap if cap else 1.0
        return ResourceSnapshot(
            running=running, queued=queued, max_concurrency=cap,
            capacity_used=round(used, 3), throttled=running >= cap,
        )
