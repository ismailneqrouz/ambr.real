"""Cost Service.

Tracks spend across every dimension (model, tool, video, call, storage,
embedding) per workspace and per agent, enforces the workspace daily budget from
the ConfigurationService, and exposes daily/monthly rollups + a simple forecast
for the frontend cost dashboard. All accounting is tenant/workspace scoped.
"""

from __future__ import annotations

import threading
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import date
from typing import Any

from backend.ai_control_plane.events import ControlPlaneEvents
from backend.ai_control_plane.execution.models import CostBreakdown
from backend.core.context import RequestContext
from backend.security.permissions import Permission
from backend.services.configuration_service import ConfigurationService
from backend.services.event_service import EventService
from backend.services.permission_service import PermissionService


@dataclass
class _Ledger:
    by_day: dict[str, float] = field(default_factory=lambda: defaultdict(float))
    by_agent: dict[str, float] = field(default_factory=lambda: defaultdict(float))
    by_dimension: dict[str, float] = field(default_factory=lambda: defaultdict(float))
    total: float = 0.0


class CostService:
    def __init__(
        self, *, config: ConfigurationService, permissions: PermissionService, events: EventService
    ) -> None:
        self._config = config
        self._permissions = permissions
        self._events = events
        self._lock = threading.RLock()
        # keyed by (tenant, workspace)
        self._ledgers: dict[tuple[str, str], _Ledger] = defaultdict(_Ledger)

    def _key(self, ctx: RequestContext) -> tuple[str, str]:
        return (ctx.require_tenant(), ctx.require_workspace())

    def daily_budget(self, ctx: RequestContext) -> float:
        return float(self._config.get(ctx, "costs.monthly_budget_usd", 2500)) / 30.0

    def remaining_daily(self, ctx: RequestContext) -> float:
        with self._lock:
            spent = self._ledgers[self._key(ctx)].by_day.get(date.today().isoformat(), 0.0)
        return max(0.0, self.daily_budget(ctx) - spent)

    def has_budget(self, ctx: RequestContext, estimated_usd: float) -> bool:
        return self.remaining_daily(ctx) >= estimated_usd

    def track(self, ctx: RequestContext, *, agent_name: str, cost: CostBreakdown) -> float:
        """Record the cost of an execution across every dimension."""
        total = cost.total_usd
        with self._lock:
            ledger = self._ledgers[self._key(ctx)]
            ledger.by_day[date.today().isoformat()] += total
            ledger.by_agent[agent_name] += total
            for dim, amount in (
                ("model", cost.model_usd), ("tool", cost.tool_usd), ("video", cost.video_usd),
                ("call", cost.call_usd), ("storage", cost.storage_usd), ("embedding", cost.embedding_usd),
            ):
                ledger.by_dimension[dim] += amount
            ledger.total += total
        self._events.publish(ctx, ControlPlaneEvents.COST_UPDATED, {"agent": agent_name, "amount_usd": total})
        return total

    def summary(self, ctx: RequestContext) -> dict[str, Any]:
        self._permissions.require(ctx, Permission.VIEW_COSTS.value)
        today = date.today().isoformat()
        with self._lock:
            ledger = self._ledgers[self._key(ctx)]
            daily = ledger.by_day.get(today, 0.0)
            monthly = sum(v for d, v in ledger.by_day.items() if d[:7] == today[:7])
            by_agent = dict(ledger.by_agent)
            by_dimension = dict(ledger.by_dimension)
            total = ledger.total
        budget = self.daily_budget(ctx)
        # Naive forecast: today's run-rate projected to 30 days.
        forecast_month = round(daily * 30, 2)
        return {
            "daily_usd": round(daily, 4),
            "monthly_usd": round(monthly, 4),
            "total_usd": round(total, 4),
            "daily_budget_usd": round(budget, 2),
            "remaining_daily_usd": round(max(0.0, budget - daily), 4),
            "forecast_month_usd": forecast_month,
            "by_agent": {k: round(v, 4) for k, v in by_agent.items()},
            "by_dimension": {k: round(v, 4) for k, v in by_dimension.items()},
        }
