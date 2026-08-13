"""Platform analytics.

A read-only roll-up across subsystems for the admin center: system metrics
(from the metrics registry), execution analytics (Execution OS metrics), AI cost
(control plane), CRM analytics (Phase 2), and security analytics (audit trail).
Reuses each subsystem's own aggregation rather than recomputing — Part 22 reuse.
"""

from __future__ import annotations

from collections import Counter
from typing import Any

from backend.core.context import RequestContext
from backend.security.permissions import Permission
from backend.services.permission_service import PermissionService


class PlatformAnalytics:
    def __init__(
        self,
        *,
        permissions: PermissionService,
        metrics,
        execution_os=None,
        control_plane_sdk=None,
        domains=None,
        audit=None,
    ) -> None:
        self._permissions = permissions
        self._metrics = metrics
        self._execution_os = execution_os
        self._ai = control_plane_sdk
        self._domains = domains
        self._audit = audit

    def overview(self, ctx: RequestContext) -> dict[str, Any]:
        self._permissions.require(ctx, Permission.VIEW_PLATFORM.value)
        out: dict[str, Any] = {"system": self._metrics.snapshot()}

        if self._execution_os is not None:
            try:
                out["executions"] = self._execution_os.metrics.overview(ctx)
            except Exception:  # noqa: BLE001
                out["executions"] = None
        if self._ai is not None:
            try:
                out["ai_cost"] = self._ai.cost.summary(ctx)
            except Exception:  # noqa: BLE001
                out["ai_cost"] = None
        if self._domains is not None:
            try:
                out["crm"] = self._domains.analytics.overview(ctx)
            except Exception:  # noqa: BLE001
                out["crm"] = None
        if self._audit is not None:
            try:
                records = self._audit.recent(ctx, limit=200)
                out["security"] = {
                    "audit_events": len(records),
                    "by_action": dict(Counter(r.action for r in records).most_common(10)),
                }
            except Exception:  # noqa: BLE001
                out["security"] = None
        return out
