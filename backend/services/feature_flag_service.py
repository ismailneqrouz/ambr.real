"""Feature flag service.

Gates capabilities per workspace / per beta-user without redeploys. A flag can be
globally enabled/disabled, enabled for a set of specific workspaces, or enabled
for a set of beta users. Resolution is: explicit workspace/user targeting wins,
else the global default.

Business code asks `is_enabled(ctx, Feature.AI_CALLS)` and raises
`FeatureDisabledError` at the gate — feature availability is never hardcoded.
"""

from __future__ import annotations

import threading
from dataclasses import dataclass, field
from enum import Enum

from backend.core.context import RequestContext
from backend.core.errors import FeatureDisabledError
from backend.events.types import EventType
from backend.services.audit_service import AuditService
from backend.services.event_service import EventService


class Feature(str, Enum):
    AI_CALLS = "ai_calls"
    VIDEO_GENERATION = "video_generation"
    ADVANCED_ANALYTICS = "advanced_analytics"
    NEW_AGENT_TYPES = "new_agent_types"
    EXPERIMENTAL = "experimental_features"


@dataclass
class FlagState:
    default_enabled: bool = False
    enabled_workspaces: set[str] = field(default_factory=set)
    disabled_workspaces: set[str] = field(default_factory=set)
    beta_user_ids: set[str] = field(default_factory=set)


# Global defaults for each feature. Overridable per tenant at runtime.
_DEFAULTS: dict[str, bool] = {
    Feature.AI_CALLS.value: True,
    Feature.VIDEO_GENERATION.value: False,
    Feature.ADVANCED_ANALYTICS.value: True,
    Feature.NEW_AGENT_TYPES.value: False,
    Feature.EXPERIMENTAL.value: False,
}


class FeatureFlagService:
    def __init__(self, *, events: EventService, audit: AuditService) -> None:
        self._events = events
        self._audit = audit
        self._lock = threading.RLock()
        # Per-tenant flag states, so tenants are isolated in feature config too.
        self._states: dict[str, dict[str, FlagState]] = {}

    def _state(self, tenant_id: str, feature: str) -> FlagState:
        with self._lock:
            tenant_flags = self._states.setdefault(tenant_id, {})
            if feature not in tenant_flags:
                tenant_flags[feature] = FlagState(default_enabled=_DEFAULTS.get(feature, False))
            return tenant_flags[feature]

    def is_enabled(self, ctx: RequestContext, feature: Feature) -> bool:
        tenant = ctx.require_tenant()
        state = self._state(tenant, feature.value)
        with self._lock:
            if ctx.workspace_id in state.disabled_workspaces:
                return False
            if ctx.workspace_id in state.enabled_workspaces:
                return True
            if ctx.actor and ctx.actor.id in state.beta_user_ids:
                return True
            return state.default_enabled

    def require(self, ctx: RequestContext, feature: Feature) -> None:
        if not self.is_enabled(ctx, feature):
            raise FeatureDisabledError(
                f"feature '{feature.value}' is not enabled", details={"feature": feature.value}
            )

    # --- administration -------------------------------------------------------

    def set_workspace_override(
        self, ctx: RequestContext, feature: Feature, *, workspace_id: str, enabled: bool
    ) -> None:
        tenant = ctx.require_tenant()
        state = self._state(tenant, feature.value)
        with self._lock:
            state.enabled_workspaces.discard(workspace_id)
            state.disabled_workspaces.discard(workspace_id)
            (state.enabled_workspaces if enabled else state.disabled_workspaces).add(workspace_id)
        self._audit.record(
            ctx, action="feature_flag.changed", target_type="feature", target_id=feature.value,
            new_value={"workspace_id": workspace_id, "enabled": enabled},
        )
        self._events.publish(
            ctx, EventType.FEATURE_FLAG_CHANGED.value, {"feature": feature.value}
        )

    def add_beta_user(self, ctx: RequestContext, feature: Feature, *, user_id: str) -> None:
        tenant = ctx.require_tenant()
        state = self._state(tenant, feature.value)
        with self._lock:
            state.beta_user_ids.add(user_id)

    def set_default(self, ctx: RequestContext, feature: Feature, *, enabled: bool) -> None:
        tenant = ctx.require_tenant()
        state = self._state(tenant, feature.value)
        with self._lock:
            state.default_enabled = enabled
        self._events.publish(
            ctx, EventType.FEATURE_FLAG_CHANGED.value, {"feature": feature.value}
        )
