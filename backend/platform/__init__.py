"""AMBR Enterprise Platform (Phase 8).

Production-hardening services that make AMBR an enterprise SaaS rather than a
working platform: observability, a unified multi-level cache, secret management,
billing, data protection, enterprise search, background jobs, and platform-wide
health/analytics — plus the explicit module boundaries that make a future
microservice split possible without redesign.

These are production-*shaped* services: real logic, real isolation, real tests.
They are backed by the same in-memory adapters as every prior phase (the
documented `AMBR_STORAGE_MODE` seam); binding them to Postgres/Redis/a KMS is a
`bootstrap` change, not a service rewrite.

Composition (`platform.py`):

    Platform
      ├─ Observability   Tracer (correlation/spans) + MetricsRegistry (Prom export)
      ├─ CacheService    unified L1–L7 layers (TTL, versioning, tenant isolation)
      ├─ SecretService   encrypted-at-rest, permission-gated, never sent to the UI
      ├─ BillingService  plans, usage meters, limits, invoices
      ├─ DataProtection  export / right-to-be-forgotten / retention / classification
      ├─ SearchService   permission-filtered cross-domain search (keyword + semantic)
      ├─ JobRegistry     scheduled background jobs (cleanup/reindex/aggregate/...)
      ├─ PlatformHealth  aggregates every dependency + module into one view
      ├─ PlatformAnalytics  system/workspace/cost/security analytics
      └─ ModuleRegistry  declared boundaries + dependency graph (microservice-ready)
"""

from backend.platform.platform import Platform, build_platform

__all__ = ["Platform", "build_platform"]
