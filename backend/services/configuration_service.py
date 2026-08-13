"""Configuration service — hierarchical, overridable runtime settings.

Resolution order (later overrides earlier):

    GLOBAL  ->  TENANT  ->  WORKSPACE  ->  USER

Nothing important is hardcoded in business logic; it reads config keys through
this service. Defaults live in `DEFAULTS` (the GLOBAL layer) and can be overridden
at any narrower scope. This is deliberately separate from `core.config.Settings`,
which is infrastructure bootstrap, not business configuration.

Backed by an in-memory layered store for the foundation phase; the same API maps
onto a config table or Redis later without touching callers.
"""

from __future__ import annotations

import threading
from enum import Enum
from typing import Any, Optional

from backend.core.context import RequestContext
from backend.events.types import EventType
from backend.services.audit_service import AuditService
from backend.services.event_service import EventService


class ConfigScope(str, Enum):
    GLOBAL = "global"
    TENANT = "tenant"
    WORKSPACE = "workspace"
    USER = "user"


# The GLOBAL defaults. Business rules reference these keys rather than literals.
DEFAULTS: dict[str, Any] = {
    "ai.enabled": True,
    "ai.max_daily_calls": 5000,
    "ai.model": "gpt-4.1",
    "ai.execution_limit_per_run": 50,
    "automation.enabled": True,
    "automation.max_concurrent_workflows": 25,
    "integrations.enabled": True,
    "costs.monthly_budget_usd": 2500,
}


class ConfigurationService:
    def __init__(self, *, events: EventService, audit: AuditService) -> None:
        self._events = events
        self._audit = audit
        self._lock = threading.RLock()
        # layer[scope][scope_id][key] = value ; GLOBAL uses a single "*" bucket.
        self._layers: dict[ConfigScope, dict[str, dict[str, Any]]] = {
            ConfigScope.GLOBAL: {"*": dict(DEFAULTS)},
            ConfigScope.TENANT: {},
            ConfigScope.WORKSPACE: {},
            ConfigScope.USER: {},
        }

    # --- resolution -----------------------------------------------------------

    def get(self, ctx: RequestContext, key: str, default: Any = None) -> Any:
        """Resolve a key through the hierarchy for the active context."""
        with self._lock:
            value: Any = self._layers[ConfigScope.GLOBAL]["*"].get(key, default)

            if ctx.tenant_id:
                value = self._layers[ConfigScope.TENANT].get(ctx.tenant_id, {}).get(key, value)
            if ctx.workspace_id:
                value = self._layers[ConfigScope.WORKSPACE].get(ctx.workspace_id, {}).get(key, value)
            if ctx.actor:
                value = self._layers[ConfigScope.USER].get(ctx.actor.id, {}).get(key, value)
            return value

    def get_effective(self, ctx: RequestContext) -> dict[str, Any]:
        """The fully-resolved config map for the active context."""
        with self._lock:
            keys = set(self._layers[ConfigScope.GLOBAL]["*"])
            for scope, scope_id in (
                (ConfigScope.TENANT, ctx.tenant_id),
                (ConfigScope.WORKSPACE, ctx.workspace_id),
                (ConfigScope.USER, ctx.actor.id if ctx.actor else None),
            ):
                if scope_id:
                    keys.update(self._layers[scope].get(scope_id, {}))
        return {key: self.get(ctx, key) for key in sorted(keys)}

    # --- mutation -------------------------------------------------------------

    def set(
        self,
        ctx: RequestContext,
        *,
        scope: ConfigScope,
        key: str,
        value: Any,
        scope_id: Optional[str] = None,
    ) -> None:
        """Set an override at a given scope.

        `scope_id` defaults to the relevant id from context (tenant/workspace/
        user). GLOBAL writes use the "*" bucket and should be rare/admin-only.
        """
        resolved_id = scope_id or self._scope_id_from_context(ctx, scope)
        with self._lock:
            bucket = self._layers[scope].setdefault(resolved_id, {})
            old = bucket.get(key)
            bucket[key] = value
        self._audit.record(
            ctx, action="settings.changed", target_type="config", target_id=f"{scope.value}:{key}",
            old_value=old, new_value=value,
        )
        self._events.publish(
            ctx, EventType.SETTINGS_CHANGED.value, {"scope": scope.value, "key": key}
        )

    def _scope_id_from_context(self, ctx: RequestContext, scope: ConfigScope) -> str:
        if scope == ConfigScope.GLOBAL:
            return "*"
        if scope == ConfigScope.TENANT:
            return ctx.require_tenant()
        if scope == ConfigScope.WORKSPACE:
            return ctx.require_workspace()
        return ctx.require_actor().id
