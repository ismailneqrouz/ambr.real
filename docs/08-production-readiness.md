# 8. Production readiness checklist

Go/no-go per item. ✅ done · 🟠 seam exists, must bind · 🔴 not started.
The honest headline: **the architecture is production-ready; the deployment is
not, because persistence and a few operational integrations are seams awaiting
binding.** None require redesign.

## Architecture & correctness

| Item | Status |
|---|---|
| Modular monolith with microservice boundaries | ✅ (`platform/modules.py`, manifests + graph) |
| Clean architecture (inward deps, no cycles) | ✅ |
| Domain-driven design | ✅ (11 CRM domains + platform services) |
| Multi-tenant / workspace / session isolation | ✅ (repository-enforced, tested) |
| Event-driven architecture | ✅ (bus + audit + realtime) |
| Event-sourcing compatible | ✅ (append-only history, versioned records) |
| CQRS-ready | 🟠 (read-side aggregators exist; materialized read models to add) |
| Versioned APIs / context / memory / knowledge / config / records | ✅ |
| 119 backend + 14 frontend tests, all green | ✅ |

## Runtime & scale

| Item | Status |
|---|---|
| Stateless, horizontally scalable pods | ✅ (K8s Deployment + HPA in `deploy/k8s`) |
| Kubernetes-ready (probes, non-root, resource limits) | ✅ |
| Liveness `/healthz` + readiness + Prometheus `/metrics` | ✅ |
| OpenTelemetry-shaped tracing + metrics | ✅ (`platform/observability`) |
| Multi-level cache (TTL, versioned, isolated) | ✅ (`platform/cache`) |
| **Persistent datastores (Postgres/Neo4j/vector/Redis/object)** | 🔴 **must bind** (adapters interfaced) |
| **Durable event bus (Kafka) + worker pool** | 🔴 **must bind** (adapter interfaced) |
| Background jobs (cleanup/reindex/aggregate/health) | ✅ (registry; needs a cron/worker to `tick`) |

## Security & compliance

| Item | Status |
|---|---|
| RBAC (granular) + ABAC seam | ✅ |
| Context Firewall + PII redaction at AI boundary | ✅ |
| Rate limiting + input validation + centralized errors | ✅ |
| Secrets encrypted at rest, never sent to frontend, audited | ✅ (crypto backend to upgrade) |
| **Production crypto backend (AES-GCM / KMS)** | 🟠 (interface exists) |
| **TLS in transit / token rotation / WAF** | 🟠 (edge + rotation to wire) |
| GDPR: export / erasure / retention / classification | ✅ |
| Audit trail on all sensitive actions | ✅ |
| Dependency scanning in CI | ✅ (`pip-audit` / `npm audit`); SAST to add |

## Delivery

| Item | Status |
|---|---|
| Docker images (backend + frontend, non-root, healthchecks) | ✅ |
| Docker Compose (local/staging stack + datastores) | ✅ |
| Kubernetes manifests (Deployment/Service/HPA/probes) | ✅ |
| Per-environment config (dev/staging/prod/enterprise) | ✅ (`deploy/env`) |
| CI: lint → test → build → scan | ✅ (`.github/workflows/ci.yml`) |
| CD: deploy/rollback | 🟠 (CI stage stubbed for your platform) |
| OpenAPI docs | ✅ (FastAPI auto: `/docs`, `/openapi.json`) |
| Architecture + module + deployment docs | ✅ (`docs/`, `ARCHITECTURE.md`) |
| **Backup & recovery tooling** | 🔴 (design in future-improvements; binds to adapters) |

## Frontend

| Item | Status |
|---|---|
| Permission-aware, role-adaptive UI | ✅ |
| Realtime (one WebSocket, no polling) | ✅ |
| Command palette + unified search | ✅ |
| Enterprise admin center | ✅ |
| Defaults to mock data | 🟠 (flip `NEXT_PUBLIC_AMBR_USE_MOCKS=false`) |
| e2e / a11y test matrix | 🟠 (unit + component done; expand) |

## Remaining gaps before launch (the short list)

1. 🔴 **Bind Postgres/Redis/Neo4j/vector/object adapters** (the one true blocker).
2. 🔴 **Bind Kafka + a worker pool** for async execution and event fan-out.
3. 🔴 **Backup/restore tooling** per datastore (PITR, disaster recovery runbooks).
4. 🟠 Upgrade secret crypto to AES-GCM/KMS; add token rotation; TLS + WAF at edge.
5. 🟠 Wire the real CrewAI/Temporal transports (Null connectors are ready to swap).
6. 🟠 Point the frontend at the live API; expand e2e coverage.

Every gap is a **binding or operational** task against an existing interface. The
architecture Phase 8 was asked to prove — enterprise-grade, isolated, observable,
scalable, and ready for external CrewAI + Temporal without redesign — is in place.
