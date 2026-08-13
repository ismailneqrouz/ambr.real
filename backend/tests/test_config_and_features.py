"""Configuration hierarchy + feature-flag resolution & isolation."""

from __future__ import annotations

from backend.services.configuration_service import ConfigScope
from backend.services.feature_flag_service import Feature
from backend.tests.conftest import provision


def test_config_hierarchy_overrides(kernel):
    acme = provision(kernel, slug="acme")
    ctx = acme.ctx

    # Global default.
    assert kernel.sdk.config.get(ctx, "ai.max_daily_calls") == 5000

    # Tenant override wins over global.
    kernel.sdk.config.set(ctx, scope=ConfigScope.TENANT, key="ai.max_daily_calls", value=1000)
    assert kernel.sdk.config.get(ctx, "ai.max_daily_calls") == 1000

    # Workspace override wins over tenant.
    kernel.sdk.config.set(ctx, scope=ConfigScope.WORKSPACE, key="ai.max_daily_calls", value=250)
    assert kernel.sdk.config.get(ctx, "ai.max_daily_calls") == 250

    # User override wins over workspace.
    kernel.sdk.config.set(ctx, scope=ConfigScope.USER, key="ai.max_daily_calls", value=10)
    assert kernel.sdk.config.get(ctx, "ai.max_daily_calls") == 10


def test_config_overrides_are_tenant_isolated(kernel):
    acme = provision(kernel, slug="acme")
    globex = provision(kernel, slug="globex")

    kernel.sdk.config.set(acme.ctx, scope=ConfigScope.TENANT, key="ai.model", value="acme-model")
    # Globex still sees the global default.
    assert kernel.sdk.config.get(globex.ctx, "ai.model") == "gpt-4.1"


def test_feature_flags_per_workspace(kernel):
    acme = provision(kernel, slug="acme")
    ws_b = kernel.sdk.identity.create_workspace(acme.ctx, name="B", slug="b")

    ctx_a = acme.ctx
    ctx_b = acme.ctx.with_workspace(ws_b.id)

    # Enable VIDEO_GENERATION (default off) for workspace A only.
    kernel.sdk.features.set_workspace_override(
        ctx_a, Feature.VIDEO_GENERATION, workspace_id=acme.workspace_id, enabled=True
    )
    assert kernel.sdk.features.is_enabled(ctx_a, Feature.VIDEO_GENERATION)
    assert not kernel.sdk.features.is_enabled(ctx_b, Feature.VIDEO_GENERATION)


def test_feature_flags_are_tenant_isolated(kernel):
    acme = provision(kernel, slug="acme")
    globex = provision(kernel, slug="globex")

    kernel.sdk.features.set_default(acme.ctx, Feature.NEW_AGENT_TYPES, enabled=True)
    assert kernel.sdk.features.is_enabled(acme.ctx, Feature.NEW_AGENT_TYPES)
    # Globex unaffected.
    assert not kernel.sdk.features.is_enabled(globex.ctx, Feature.NEW_AGENT_TYPES)
