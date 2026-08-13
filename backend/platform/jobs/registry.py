"""Background job registry + runner.

Scheduled maintenance work — cache refresh, metrics aggregation, health checks,
knowledge/vector reindex, data-quality scans. Jobs register a handler and an
interval; `tick` runs the ones that are due (called by a worker loop or Temporal
cron in production — no hidden threads here). Each run is recorded with duration
and status for the observability views. Handlers do real work by calling the
relevant services; a job with no wired service is simply not registered.
"""

from __future__ import annotations

import threading
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Callable, Optional

from backend.core.context import RequestContext
from backend.core.errors import NotFoundError
from backend.core.ids import new_id
from backend.core.logging import get_logger
from backend.security.permissions import Permission
from backend.services.permission_service import PermissionService

logger = get_logger("ambr.platform.jobs")

JobHandler = Callable[[RequestContext], dict[str, Any]]


@dataclass
class _Job:
    name: str
    handler: JobHandler
    interval_seconds: int
    description: str = ""
    last_run: Optional[float] = None


@dataclass
class JobRun:
    id: str
    job: str
    started_at: datetime
    duration_ms: int
    status: str
    result: dict[str, Any] = field(default_factory=dict)
    error: Optional[str] = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id, "job": self.job, "started_at": self.started_at.isoformat(),
            "duration_ms": self.duration_ms, "status": self.status, "result": self.result, "error": self.error,
        }


class JobRegistry:
    def __init__(self, *, permissions: PermissionService) -> None:
        self._permissions = permissions
        self._lock = threading.RLock()
        self._jobs: dict[str, _Job] = {}
        self._runs: list[JobRun] = []

    def register(self, name: str, handler: JobHandler, *, interval_seconds: int, description: str = "") -> None:
        with self._lock:
            self._jobs[name] = _Job(name=name, handler=handler, interval_seconds=interval_seconds, description=description)

    def list_jobs(self, ctx: RequestContext) -> list[dict[str, Any]]:
        self._permissions.require(ctx, Permission.VIEW_PLATFORM.value)
        with self._lock:
            return [
                {"name": j.name, "interval_seconds": j.interval_seconds, "description": j.description,
                 "last_run": j.last_run}
                for j in self._jobs.values()
            ]

    def run(self, ctx: RequestContext, name: str) -> JobRun:
        self._permissions.require(ctx, Permission.MANAGE_PLATFORM.value)
        with self._lock:
            job = self._jobs.get(name)
        if not job:
            raise NotFoundError(f"job '{name}' not found")
        return self._execute(ctx, job)

    def tick(self, ctx: RequestContext, *, now: Optional[float] = None) -> list[JobRun]:
        """Run every job whose interval has elapsed."""
        self._permissions.require(ctx, Permission.MANAGE_PLATFORM.value)
        now = now or time.time()
        due: list[_Job] = []
        with self._lock:
            for job in self._jobs.values():
                if job.last_run is None or (now - job.last_run) >= job.interval_seconds:
                    due.append(job)
        return [self._execute(ctx, job) for job in due]

    def recent_runs(self, ctx: RequestContext, *, limit: int = 50) -> list[JobRun]:
        self._permissions.require(ctx, Permission.VIEW_PLATFORM.value)
        with self._lock:
            return self._runs[-limit:]

    def _execute(self, ctx: RequestContext, job: _Job) -> JobRun:
        started = time.perf_counter()
        run = JobRun(id=new_id("jobrun"), job=job.name, started_at=datetime.now(timezone.utc), duration_ms=0, status="running")
        try:
            run.result = job.handler(ctx) or {}
            run.status = "completed"
        except Exception as exc:  # noqa: BLE001 - job failures are recorded, not raised
            run.status = "failed"
            run.error = str(exc)
            logger.warning("job %s failed: %s", job.name, exc)
        run.duration_ms = int((time.perf_counter() - started) * 1000)
        with self._lock:
            job.last_run = time.time()
            self._runs.append(run)
        return run


def register_default_jobs(
    registry: JobRegistry,
    *,
    metrics=None,
    health=None,
    cache=None,
    context_engine=None,
) -> None:
    """Register AMBR's built-in maintenance jobs, wired to real services."""

    if metrics is not None:
        def metrics_aggregation(ctx: RequestContext) -> dict[str, Any]:
            snap = metrics.snapshot()
            return {"counters": len(snap.get("counters", {})), "histograms": len(snap.get("histograms", {}))}

        registry.register("metrics_aggregation", metrics_aggregation, interval_seconds=60, description="Roll up metric series")

    if health is not None:
        def health_check(ctx: RequestContext) -> dict[str, Any]:
            overview = health.overview(ctx)
            return {"overall": overview.get("overall")}

        registry.register("health_check", health_check, interval_seconds=30, description="Probe dependency health")

    if cache is not None:
        from backend.platform.cache.service import CacheLayer

        def cache_refresh(ctx: RequestContext) -> dict[str, Any]:
            cache.invalidate_layer(ctx, CacheLayer.REQUEST)
            return {"refreshed": "l1_request"}

        registry.register("cache_refresh", cache_refresh, interval_seconds=300, description="Cycle short-lived caches")

    if context_engine is not None:
        def knowledge_reindex(ctx: RequestContext) -> dict[str, Any]:
            count = context_engine.knowledge.index(ctx)
            return {"documents_indexed": count}

        registry.register("knowledge_reindex", knowledge_reindex, interval_seconds=3600, description="Re-embed knowledge documents")
