"""Enterprise Platform (Phase 8) — secrets, cache, billing, search, jobs, isolation."""

from __future__ import annotations

import pytest

from backend.core.errors import AuthorizationError, ValidationError
from backend.platform.cache.service import CacheLayer
from backend.platform.secrets.encryptor import HmacStreamEncryptor
from backend.tests.conftest import owner_context, provision


# --- secrets: real encryption-at-rest ----------------------------------------

def test_encryptor_round_trip_and_tamper_detection():
    enc = HmacStreamEncryptor("master-key")
    token = enc.encrypt("sk-secret-value")
    assert token != "sk-secret-value"
    assert enc.decrypt(token) == "sk-secret-value"
    # Tampering with the ciphertext fails authentication.
    salt, nonce, ct, tag = token.split(".")
    tampered = ".".join([salt, nonce, ct[:-2] + ("00" if ct[-2:] != "00" else "11"), tag])
    with pytest.raises(ValueError):
        enc.decrypt(tampered)


def test_secret_never_exposes_plaintext_in_metadata(kernel):
    acme = provision(kernel, slug="acme")
    kernel.sdk.platform.secrets.put(acme.ctx, name="openai_api_key", value="sk-supersecret-1234", provider="openai")
    meta = kernel.sdk.platform.secrets.list(acme.ctx)[0]
    assert "ciphertext" not in meta and "value" not in meta
    assert meta["hint"].endswith("1234")  # only a last-4 hint
    # Trusted server-side reveal returns the plaintext.
    assert kernel.sdk.platform.secrets.reveal(acme.ctx, "openai_api_key") == "sk-supersecret-1234"


def test_secrets_are_tenant_isolated(kernel):
    acme = provision(kernel, slug="acme")
    globex = provision(kernel, slug="globex")
    kernel.sdk.platform.secrets.put(acme.ctx, name="k", value="v", provider="p")
    assert kernel.sdk.platform.secrets.list(globex.ctx) == []


def test_workspace_scoped_secret_isolated_across_workspaces(kernel):
    """A workspace-scoped secret must not be visible, revealable, or rotatable
    from a sibling workspace in the same tenant; a tenant-scoped one must be."""
    from backend.platform.secrets.service import SecretScope

    acme = provision(kernel, slug="acme")
    ws2 = kernel.sdk.identity.create_workspace(acme.ctx, name="EMEA", slug="emea")
    c1, c2 = acme.ctx, acme.ctx.with_workspace(ws2.id)
    S = kernel.sdk.platform.secrets

    S.put(c1, name="ws_key", value="v-1111", scope=SecretScope.WORKSPACE)
    assert "ws_key" not in [s["name"] for s in S.list(c2)]      # not visible cross-workspace
    assert "ws_key" in [s["name"] for s in S.list(c1)]          # visible in its own workspace
    with pytest.raises(Exception):
        S.reveal(c2, "ws_key")                                  # not revealable cross-workspace

    # Same name in ws2 is a *separate* secret — rotation must not bleed.
    S.put(c2, name="ws_key", value="v-2222", scope=SecretScope.WORKSPACE)
    assert S.reveal(c1, "ws_key") == "v-1111"
    assert S.reveal(c2, "ws_key") == "v-2222"

    # Tenant-scoped secrets remain visible tenant-wide.
    S.put(c1, name="tenant_key", value="v-9999", scope=SecretScope.TENANT)
    assert "tenant_key" in [s["name"] for s in S.list(c2)]
    assert S.reveal(c2, "tenant_key") == "v-9999"


def test_secret_requires_permission(kernel):
    acme = provision(kernel, slug="acme")
    viewer = kernel.sdk.identity.create_user(
        acme.ctx, email="v@acme.com", name="V", role_names=["viewer"],
        workspace_ids=[acme.workspace_id], password="password12345",
    )
    vctx = owner_context(kernel, tenant_id=acme.tenant_id, user_id=viewer.id, workspace_id=acme.workspace_id)
    with pytest.raises(AuthorizationError):
        kernel.sdk.platform.secrets.put(vctx, name="k", value="v")


# --- cache: TTL, isolation, versioned invalidation ---------------------------

def test_cache_hit_miss_and_isolation(kernel):
    acme = provision(kernel, slug="acme")
    globex = provision(kernel, slug="globex")
    cache = kernel.sdk.platform.cache
    cache.set(acme.ctx, CacheLayer.WORKSPACE, "k", {"v": 1})
    assert cache.get(acme.ctx, CacheLayer.WORKSPACE, "k") == {"v": 1}
    # Another tenant sharing the same key sees nothing.
    assert cache.get(globex.ctx, CacheLayer.WORKSPACE, "k") is None


def test_cache_layer_invalidation(kernel):
    acme = provision(kernel, slug="acme")
    cache = kernel.sdk.platform.cache
    cache.set(acme.ctx, CacheLayer.CONTEXT, "k", "x")
    cache.invalidate_layer(acme.ctx, CacheLayer.CONTEXT)
    assert cache.get(acme.ctx, CacheLayer.CONTEXT, "k") is None


def test_cache_ttl_expiry(kernel):
    acme = provision(kernel, slug="acme")
    cache = kernel.sdk.platform.cache
    cache.set(acme.ctx, CacheLayer.REQUEST, "k", "x", ttl=0)
    import time

    time.sleep(0.01)
    assert cache.get(acme.ctx, CacheLayer.REQUEST, "k") is None


# --- billing -----------------------------------------------------------------

def test_billing_limits_and_invoice(kernel):
    acme = provision(kernel, slug="acme")
    b = kernel.sdk.platform.billing
    assert b.subscription(acme.ctx)["plan"] == "trial"
    # trial allows 100 executions/day.
    b.record_usage(acme.ctx, "executions_day", 99)
    assert b.check_limit(acme.ctx, "executions_day", 1) is True
    assert b.check_limit(acme.ctx, "executions_day", 5) is False
    b.set_plan(acme.ctx, "pro")
    assert b.subscription(acme.ctx)["plan"] == "pro"
    invoice = b.invoice(acme.ctx)
    assert invoice["total_usd"] >= 499  # base pro price


def test_billing_rejects_unknown_plan(kernel):
    acme = provision(kernel, slug="acme")
    with pytest.raises(ValidationError):
        kernel.sdk.platform.billing.set_plan(acme.ctx, "unobtainium")


# --- enterprise search: permission-filtered ----------------------------------

def test_search_is_permission_filtered(kernel):
    acme = provision(kernel, slug="acme")
    kernel.sdk.domains.companies.create_company(acme.ctx, name="Nimbus Logistics", industry="Logistics")
    hits = kernel.sdk.search.query(acme.ctx, "nimbus")
    assert any(h.kind == "company" and "Nimbus" in h.title for h in hits)

    # A user without company view permission gets no company hits.
    rep = kernel.sdk.identity.create_user(
        acme.ctx, email="rep@acme.com", name="Rep", role_names=["analyst"],
        workspace_ids=[acme.workspace_id], password="password12345",
    )
    # analyst has view perms; craft a context stripped of company view to prove filtering.
    actx = owner_context(kernel, tenant_id=acme.tenant_id, user_id=rep.id, workspace_id=acme.workspace_id)
    stripped = actx.with_permissions(frozenset(p for p in actx.permissions if p != "can_view_companies"))
    assert all(h.kind != "company" for h in kernel.sdk.search.query(stripped, "nimbus"))


# --- data protection ---------------------------------------------------------

def test_data_export_and_erasure(kernel):
    acme = provision(kernel, slug="acme")
    lead = kernel.sdk.domains.leads.create_lead(acme.ctx, company_id="c1", source="inbound")
    export = kernel.sdk.platform.data_protection.export(acme.ctx, subject_type="lead", subject_id=lead.id)
    assert export["subject_id"] == lead.id and export["record"] is not None
    result = kernel.sdk.platform.data_protection.erase(acme.ctx, subject_type="lead", subject_id=lead.id, reason="gdpr")
    assert "crm.lead" in result["erased"]
    # The lead is gone from the CRM.
    assert kernel.sdk.domains.leads.find(acme.ctx, lead.id) is None


# --- health, jobs, modules ---------------------------------------------------

def test_platform_health_and_modules(kernel):
    acme = provision(kernel, slug="acme")
    health = kernel.sdk.platform.health.overview(acme.ctx)
    assert health["overall"] in ("healthy", "warning", "critical", "offline")
    assert health["module_count"] >= 10
    graph = kernel.sdk.platform.modules.graph()
    assert len(graph["nodes"]) >= 10 and len(graph["edges"]) > 0


def test_background_job_runs(kernel):
    acme = provision(kernel, slug="acme")
    jobs = kernel.sdk.platform.jobs
    assert any(j["name"] == "health_check" for j in jobs.list(acme.ctx))
    run = jobs.run(acme.ctx, "health_check")
    assert run.status == "completed"


def test_metrics_recorded(kernel):
    kernel.sdk.platform.observability.increment("unit_test_counter", 2)
    assert "unit_test_counter" in kernel.sdk.platform.observability.metrics()["counters"]
