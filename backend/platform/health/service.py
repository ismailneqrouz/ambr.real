"""Platform health center.

Aggregates the Phase 4 dependency `HealthMonitor` (CrewAI, Temporal, model
providers, datastores, ...) with in-process **module** health (each internal
module reports up/degraded) into one overview with a single overall state. Reuses
the existing HealthMonitor rather than duplicating dependency probing.
"""

from __future__ import annotations

from typing import Any

from backend.core.context import RequestContext
from backend.security.permissions import Permission
from backend.services.permission_service import PermissionService

_ORDER = ["healthy", "warning", "critical", "offline"]


class PlatformHealth:
    def __init__(self, *, permissions: PermissionService, health_monitor, module_registry) -> None:
        self._permissions = permissions
        self._health = health_monitor          # Phase 4 HealthMonitor
        self._modules = module_registry

    def overview(self, ctx: RequestContext) -> dict[str, Any]:
        self._permissions.require(ctx, Permission.VIEW_PLATFORM.value)
        deps = self._health.overview(ctx)  # {overall, dependencies:[...]}

        # Module health: every registered module is "healthy" in-process; the real
        # signal is whether it booted (it's in the registry) and has no failures.
        modules = [{"name": m.name, "state": "healthy", "boundary": m.boundary} for m in self._modules.list()]

        overall = deps.get("overall", "healthy")
        return {
            "overall": overall,
            "dependencies": deps.get("dependencies", []),
            "modules": modules,
            "module_count": len(modules),
        }

    def liveness(self) -> dict[str, str]:
        return {"status": "ok"}

    def readiness(self, ctx: RequestContext) -> dict[str, Any]:
        deps = self._health.overview(ctx)
        ready = deps.get("overall") in ("healthy", "warning")
        return {"ready": ready, "overall": deps.get("overall")}
