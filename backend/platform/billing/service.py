"""Billing service.

Plans, per-tenant subscriptions, usage meters (seats, executions, tokens,
storage, AI spend), plan limits, and computed invoices. This is the metering +
entitlement foundation a Stripe integration plugs into later — AMBR owns the
usage truth; Stripe would own payment. Billing is tenant-scoped (not workspace):
a customer is billed as one account.
"""

from __future__ import annotations

import threading
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import date
from typing import Any

from backend.core.context import RequestContext
from backend.core.errors import ValidationError
from backend.security.permissions import Permission
from backend.services.permission_service import PermissionService

# Meter → included allowance per plan, and unit overage price (USD).
PLANS: dict[str, dict[str, Any]] = {
    "trial": {"price_usd": 0, "limits": {"seats": 3, "executions_day": 100, "tokens_day": 100_000, "storage_mb": 500}, "overage": {}},
    "pro": {"price_usd": 499, "limits": {"seats": 25, "executions_day": 5_000, "tokens_day": 5_000_000, "storage_mb": 50_000}, "overage": {"executions_day": 0.02, "tokens_day": 0.000002}},
    "enterprise": {"price_usd": 2499, "limits": {"seats": 500, "executions_day": 100_000, "tokens_day": 200_000_000, "storage_mb": 1_000_000}, "overage": {"executions_day": 0.01, "tokens_day": 0.000001}},
}

_METERS = ("seats", "executions_day", "tokens_day", "storage_mb", "ai_cost_usd")


@dataclass
class _Account:
    plan: str = "trial"
    # usage[meter][day] = amount  (day-scoped for the *_day meters, "*" for totals)
    usage: dict[str, dict[str, float]] = field(default_factory=lambda: defaultdict(lambda: defaultdict(float)))


class BillingService:
    def __init__(self, *, permissions: PermissionService) -> None:
        self._permissions = permissions
        self._lock = threading.RLock()
        self._accounts: dict[str, _Account] = defaultdict(_Account)

    def _acct(self, ctx: RequestContext) -> _Account:
        return self._accounts[ctx.require_tenant()]

    def get_subscription(self, ctx: RequestContext) -> dict[str, Any]:
        self._permissions.require(ctx, Permission.MANAGE_BILLING.value)
        acct = self._acct(ctx)
        plan = PLANS[acct.plan]
        return {"plan": acct.plan, "price_usd": plan["price_usd"], "limits": plan["limits"]}

    def set_plan(self, ctx: RequestContext, plan: str) -> dict[str, Any]:
        self._permissions.require(ctx, Permission.MANAGE_BILLING.value)
        if plan not in PLANS:
            raise ValidationError(f"unknown plan '{plan}'", details={"plans": list(PLANS)})
        with self._lock:
            self._acct(ctx).plan = plan
        return self.get_subscription(ctx)

    def record_usage(self, ctx: RequestContext, meter: str, amount: float = 1.0) -> None:
        if meter not in _METERS:
            raise ValidationError(f"unknown meter '{meter}'")
        key = date.today().isoformat() if meter.endswith("_day") else "*"
        with self._lock:
            self._acct(ctx).usage[meter][key] += amount

    def _current(self, acct: _Account, meter: str) -> float:
        key = date.today().isoformat() if meter.endswith("_day") else "*"
        return acct.usage[meter].get(key, 0.0)

    def check_limit(self, ctx: RequestContext, meter: str, requested: float = 1.0) -> bool:
        acct = self._acct(ctx)
        limit = PLANS[acct.plan]["limits"].get(meter)
        if limit is None:
            return True
        return self._current(acct, meter) + requested <= limit

    def usage(self, ctx: RequestContext) -> dict[str, Any]:
        self._permissions.require(ctx, Permission.MANAGE_BILLING.value)
        acct = self._acct(ctx)
        limits = PLANS[acct.plan]["limits"]
        return {
            meter: {
                "used": round(self._current(acct, meter), 4),
                "limit": limits.get(meter),
                "utilization": round(self._current(acct, meter) / limits[meter], 3) if limits.get(meter) else None,
            }
            for meter in _METERS
        }

    def invoice(self, ctx: RequestContext) -> dict[str, Any]:
        """Compute the current invoice: base plan price + metered overages."""
        self._permissions.require(ctx, Permission.MANAGE_BILLING.value)
        acct = self._acct(ctx)
        plan = PLANS[acct.plan]
        line_items = [{"description": f"{acct.plan} plan", "amount_usd": plan["price_usd"]}]
        for meter, price in plan.get("overage", {}).items():
            over = max(0.0, self._current(acct, meter) - plan["limits"].get(meter, 0))
            if over > 0:
                line_items.append({"description": f"{meter} overage ({over:.0f})", "amount_usd": round(over * price, 2)})
        total = round(sum(li["amount_usd"] for li in line_items), 2)
        return {"plan": acct.plan, "line_items": line_items, "total_usd": total, "period": date.today().strftime("%Y-%m")}
