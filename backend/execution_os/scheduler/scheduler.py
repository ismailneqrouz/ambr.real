"""Scheduler.

Holds scheduled jobs — a `run_at` timestamp, a fixed `interval_seconds`, or a
`cron`-like spec — each carrying an execution spec (type + inputs). `due_jobs`
returns the jobs ready to fire at a given time; `run_due` materializes them into
executions through an injected creator callback. Time-driven firing is a `tick`
the runtime (or a test) calls — no hidden background threads.
"""

from __future__ import annotations

import threading
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import Any, Callable, Optional

from backend.core.context import RequestContext
from backend.core.ids import new_id


@dataclass
class ScheduledJob:
    id: str
    tenant_id: str
    workspace_id: str
    execution_type: str
    inputs: dict[str, Any] = field(default_factory=dict)
    run_at: Optional[datetime] = None
    interval_seconds: Optional[int] = None
    cron: Optional[str] = None
    next_run: Optional[datetime] = None
    enabled: bool = True
    created_by: Optional[str] = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id, "execution_type": self.execution_type, "inputs": self.inputs,
            "run_at": self.run_at.isoformat() if self.run_at else None,
            "interval_seconds": self.interval_seconds, "cron": self.cron,
            "next_run": self.next_run.isoformat() if self.next_run else None,
            "enabled": self.enabled,
        }


class Scheduler:
    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._jobs: dict[str, ScheduledJob] = {}

    def schedule(
        self,
        ctx: RequestContext,
        *,
        execution_type: str,
        inputs: Optional[dict[str, Any]] = None,
        run_at: Optional[datetime] = None,
        interval_seconds: Optional[int] = None,
        cron: Optional[str] = None,
    ) -> ScheduledJob:
        job = ScheduledJob(
            id=new_id("sched"), tenant_id=ctx.require_tenant(), workspace_id=ctx.require_workspace(),
            execution_type=execution_type, inputs=inputs or {}, run_at=run_at,
            interval_seconds=interval_seconds, cron=cron,
            next_run=run_at or (datetime.now(timezone.utc) + timedelta(seconds=interval_seconds)) if (run_at or interval_seconds) else datetime.now(timezone.utc),
            created_by=ctx.actor.id if ctx.actor else None,
        )
        with self._lock:
            self._jobs[job.id] = job
        return job

    def list(self, ctx: RequestContext) -> list[ScheduledJob]:
        tenant, workspace = ctx.require_tenant(), ctx.require_workspace()
        with self._lock:
            return [j for j in self._jobs.values() if j.tenant_id == tenant and j.workspace_id == workspace]

    def cancel(self, ctx: RequestContext, job_id: str) -> None:
        with self._lock:
            job = self._jobs.get(job_id)
            if job and job.tenant_id == ctx.tenant_id:
                job.enabled = False

    def due_jobs(self, ctx: RequestContext, *, now: Optional[datetime] = None) -> list[ScheduledJob]:
        now = now or datetime.now(timezone.utc)
        return [j for j in self.list(ctx) if j.enabled and j.next_run and j.next_run <= now]

    def run_due(
        self,
        ctx: RequestContext,
        creator: Callable[[RequestContext, ScheduledJob], Any],
        *,
        now: Optional[datetime] = None,
    ) -> list[Any]:
        """Fire due jobs via `creator`, advancing recurring jobs' next_run."""
        now = now or datetime.now(timezone.utc)
        fired: list[Any] = []
        for job in self.due_jobs(ctx, now=now):
            fired.append(creator(ctx, job))
            with self._lock:
                if job.interval_seconds:
                    job.next_run = now + timedelta(seconds=job.interval_seconds)
                else:
                    job.enabled = False  # one-shot
        return fired
