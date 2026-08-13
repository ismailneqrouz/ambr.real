"""Platform SDK (Phase 8).

Extends AMBR's internal language with the enterprise platform, grouped under
`sdk.platform`, with `sdk.search` / `sdk.billing` aliased at the top level. Every
method takes an explicit RequestContext (secrets/billing/data-protection are all
permission-gated in the services).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from backend.core.context import RequestContext
from backend.platform.platform import Platform


class ObservabilityNamespace:
    def __init__(self, p: Platform) -> None:
        self._p = p

    def metrics(self) -> dict[str, Any]:
        return self._p.metrics.snapshot()

    def prometheus(self) -> str:
        return self._p.metrics.export_prometheus()

    def traces(self, *, trace_id: str | None = None, limit: int = 100):
        return [s.to_dict() for s in self._p.tracer.recent(trace_id=trace_id, limit=limit)]

    def increment(self, name: str, value: float = 1.0, **labels: str) -> None:
        self._p.metrics.increment(name, value, labels=labels or None)

    def observe(self, name: str, value: float, **labels: str) -> None:
        self._p.metrics.observe(name, value, labels=labels or None)


class CacheNamespace:
    def __init__(self, p: Platform) -> None:
        self._p = p

    def get(self, ctx: RequestContext, layer, key: str):
        return self._p.cache.get(ctx, layer, key)

    def set(self, ctx: RequestContext, layer, key: str, value, **kwargs):
        self._p.cache.set(ctx, layer, key, value, **kwargs)

    def invalidate_layer(self, ctx: RequestContext, layer):
        self._p.cache.invalidate_layer(ctx, layer)

    def stats(self, ctx: RequestContext):
        return self._p.cache.stats(ctx)


class SecretsNamespace:
    def __init__(self, p: Platform) -> None:
        self._p = p

    def put(self, ctx: RequestContext, **kwargs):
        return self._p.secrets.put(ctx, **kwargs)

    def list(self, ctx: RequestContext):
        return self._p.secrets.list_metadata(ctx)

    def reveal(self, ctx: RequestContext, name: str) -> str:
        return self._p.secrets.reveal(ctx, name)

    def delete(self, ctx: RequestContext, name: str):
        self._p.secrets.delete(ctx, name)


class BillingNamespace:
    def __init__(self, p: Platform) -> None:
        self._p = p

    def subscription(self, ctx: RequestContext):
        return self._p.billing.get_subscription(ctx)

    def set_plan(self, ctx: RequestContext, plan: str):
        return self._p.billing.set_plan(ctx, plan)

    def usage(self, ctx: RequestContext):
        return self._p.billing.usage(ctx)

    def invoice(self, ctx: RequestContext):
        return self._p.billing.invoice(ctx)

    def record_usage(self, ctx: RequestContext, meter: str, amount: float = 1.0):
        self._p.billing.record_usage(ctx, meter, amount)

    def check_limit(self, ctx: RequestContext, meter: str, requested: float = 1.0) -> bool:
        return self._p.billing.check_limit(ctx, meter, requested)


class DataProtectionNamespace:
    def __init__(self, p: Platform) -> None:
        self._p = p

    def export(self, ctx: RequestContext, *, subject_type: str, subject_id: str):
        return self._p.data_protection.export_subject(ctx, subject_type=subject_type, subject_id=subject_id)

    def erase(self, ctx: RequestContext, *, subject_type: str, subject_id: str, reason: str = ""):
        return self._p.data_protection.erase_subject(ctx, subject_type=subject_type, subject_id=subject_id, reason=reason)

    def retention(self, ctx: RequestContext):
        return self._p.data_protection.retention_policy(ctx)


class SearchNamespace:
    def __init__(self, p: Platform) -> None:
        self._p = p

    def query(self, ctx: RequestContext, query: str, *, limit: int = 20):
        return self._p.search.search(ctx, query, limit=limit)


class HealthNamespace:
    def __init__(self, p: Platform) -> None:
        self._p = p

    def overview(self, ctx: RequestContext):
        return self._p.health.overview(ctx)

    def liveness(self):
        return self._p.health.liveness()

    def readiness(self, ctx: RequestContext):
        return self._p.health.readiness(ctx)


class AnalyticsNamespace:
    def __init__(self, p: Platform) -> None:
        self._p = p

    def overview(self, ctx: RequestContext):
        return self._p.analytics.overview(ctx)


class JobsNamespace:
    def __init__(self, p: Platform) -> None:
        self._p = p

    def list(self, ctx: RequestContext):
        return self._p.jobs.list_jobs(ctx)

    def run(self, ctx: RequestContext, name: str):
        return self._p.jobs.run(ctx, name)

    def tick(self, ctx: RequestContext):
        return self._p.jobs.tick(ctx)

    def runs(self, ctx: RequestContext):
        return self._p.jobs.recent_runs(ctx)


class ModulesNamespace:
    def __init__(self, p: Platform) -> None:
        self._p = p

    def list(self):
        return [{"name": m.name, "boundary": m.boundary, "responsibilities": m.responsibilities,
                 "depends_on": list(m.depends_on), "api_prefix": m.api_prefix} for m in self._p.modules.list()]

    def graph(self):
        return self._p.modules.dependency_graph()

    def boundaries(self):
        return self._p.modules.boundaries()


@dataclass
class PlatformSDK:
    observability: ObservabilityNamespace
    cache: CacheNamespace
    secrets: SecretsNamespace
    billing: BillingNamespace
    data_protection: DataProtectionNamespace
    search: SearchNamespace
    health: HealthNamespace
    analytics: AnalyticsNamespace
    jobs: JobsNamespace
    modules: ModulesNamespace


def build_platform_sdk(platform: Platform) -> PlatformSDK:
    return PlatformSDK(
        observability=ObservabilityNamespace(platform),
        cache=CacheNamespace(platform),
        secrets=SecretsNamespace(platform),
        billing=BillingNamespace(platform),
        data_protection=DataProtectionNamespace(platform),
        search=SearchNamespace(platform),
        health=HealthNamespace(platform),
        analytics=AnalyticsNamespace(platform),
        jobs=JobsNamespace(platform),
        modules=ModulesNamespace(platform),
    )
