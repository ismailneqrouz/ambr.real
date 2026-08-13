"""Execution Telemetry (Part 18).

Aggregates timing and success/failure signals across executions per (tenant,
workspace): queue time, agent time, workflow time, tool time, retry count, and
rolling success/failure rates. Fed by the gateway on every execution; read by the
frontend for the execution telemetry views.
"""

from __future__ import annotations

import threading
from collections import defaultdict
from dataclasses import dataclass
from typing import Any

from backend.ai_control_plane.execution.models import Telemetry
from backend.core.context import RequestContext


@dataclass
class _Agg:
    count: int = 0
    successes: int = 0
    failures: int = 0
    retries: int = 0
    queue_ms: int = 0
    agent_ms: int = 0
    workflow_ms: int = 0
    tool_ms: int = 0
    total_ms: int = 0


class TelemetryService:
    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._aggs: dict[tuple[str, str], _Agg] = defaultdict(_Agg)

    def _key(self, ctx: RequestContext) -> tuple[str, str]:
        return (ctx.require_tenant(), ctx.require_workspace())

    def record(
        self, ctx: RequestContext, *, telemetry: Telemetry, success: bool, retries: int
    ) -> None:
        with self._lock:
            agg = self._aggs[self._key(ctx)]
            agg.count += 1
            agg.successes += int(success)
            agg.failures += int(not success)
            agg.retries += retries
            agg.queue_ms += telemetry.queue_ms
            agg.agent_ms += telemetry.agent_ms
            agg.workflow_ms += telemetry.workflow_ms
            agg.tool_ms += telemetry.tool_ms
            agg.total_ms += telemetry.total_ms

    def summary(self, ctx: RequestContext) -> dict[str, Any]:
        with self._lock:
            agg = self._aggs[self._key(ctx)]
            count = agg.count or 1
            return {
                "executions": agg.count,
                "success_rate": round(agg.successes / count, 3),
                "failure_rate": round(agg.failures / count, 3),
                "avg_queue_ms": agg.queue_ms // count,
                "avg_agent_ms": agg.agent_ms // count,
                "avg_workflow_ms": agg.workflow_ms // count,
                "avg_tool_ms": agg.tool_ms // count,
                "avg_total_ms": agg.total_ms // count,
                "total_retries": agg.retries,
            }
