"""Context foundation service.

The Context Foundation is the seam where, in future phases, a request's raw
identity context gets enriched with the *business* context an AI execution needs:
the relevant account, recent activity, retrieved knowledge, and memory. In this
phase it assembles a minimal, structured context bundle from what is already
known (tenant, workspace, user, effective config, active features) so downstream
consumers have one shape to depend on.

Keeping this as its own service means enrichment can grow (graph lookups, vector
retrieval) without changing how callers request context.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from backend.core.context import RequestContext
from backend.services.configuration_service import ConfigurationService
from backend.services.feature_flag_service import Feature, FeatureFlagService


@dataclass
class ContextBundle:
    """A structured, serializable snapshot of the operating context.

    This is what a future CrewAI dispatch would be handed as its grounding
    context. Extend it (account, memories, knowledge) in later phases; the shape
    is intentionally additive.
    """

    request_id: str
    tenant_id: str | None
    workspace_id: str | None
    actor_id: str | None
    permissions: list[str]
    config: dict[str, Any] = field(default_factory=dict)
    enabled_features: list[str] = field(default_factory=list)
    # Reserved for future enrichment layers.
    account: dict[str, Any] | None = None
    memory: dict[str, Any] | None = None
    knowledge: list[Any] = field(default_factory=list)


class ContextService:
    def __init__(
        self, *, config: ConfigurationService, features: FeatureFlagService
    ) -> None:
        self._config = config
        self._features = features

    def build_bundle(self, ctx: RequestContext) -> ContextBundle:
        enabled = [f.value for f in Feature if self._safe_feature(ctx, f)]
        return ContextBundle(
            request_id=ctx.request_id,
            tenant_id=ctx.tenant_id,
            workspace_id=ctx.workspace_id,
            actor_id=ctx.actor.id if ctx.actor else None,
            permissions=sorted(ctx.permissions),
            config=self._config.get_effective(ctx) if ctx.tenant_id else {},
            enabled_features=enabled,
        )

    def _safe_feature(self, ctx: RequestContext, feature: Feature) -> bool:
        if not ctx.tenant_id:
            return False
        return self._features.is_enabled(ctx, feature)
