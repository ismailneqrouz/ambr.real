# 6. Scalability assessment

Target load per the phase brief: thousands of companies, hundreds of thousands of
users, millions of AI executions, hundreds of millions of CRM records. Assessed at
four customer tiers. The architecture is designed for horizontal scale; the
current *implementation* (in-memory) tops out at one process — so each tier below
states what must be bound, not rewritten.

Key property: AMBR pods are **stateless**. All state is in the (to-be-bound)
datastores. Scaling out is adding pods behind the Service (the K8s manifest
already declares an HPA, 3→30 replicas at 65% CPU).

## 10 customers (design partners / early enterprise)

- **Data:** ~100K CRM records, ~10K executions/day.
- **Infra:** single Postgres (RLS per tenant), single Redis, single Neo4j, one
  vector namespace, 3 backend pods, 2 frontend pods.
- **Bottlenecks:** none architectural. The synchronous event bus is fine here.
- **Effort:** bind the adapters (tech debt #1). This is the launch config.

## 100 customers

- **Data:** ~5M CRM records, ~200K executions/day.
- **Infra:** Postgres primary + read replica; Redis for cache + rate limits; the
  event bus **must** become Kafka (tech debt #2) with a worker pool consuming
  execution/automation topics; vector DB (Qdrant/pgvector) for real ANN.
- **Bottlenecks:** synchronous execution dispatch — move to workers. Repository
  `list`-then-filter (debt #5) disappears with indexed SQL.
- **Scaling knobs already present:** per-workspace concurrency (ResourceManager /
  ResourceScheduler), per-tenant rate limits, per-plan billing limits.

## 1,000 customers

- **Data:** ~50M CRM records, ~2M executions/day, hundreds of concurrent AI runs.
- **Infra:** Postgres partitioned/sharded by tenant (the isolation model already
  keys everything on `tenant_id`, so sharding is a routing concern, not a schema
  change); Kafka partitioned by `tenant_id` (preserves per-tenant ordering while
  scaling); CQRS read models for analytics/search (debt after #2); a CDN for the
  frontend.
- **Bottlenecks:** cross-tenant aggregate queries (platform analytics) — solve
  with materialized read models updated by event consumers. Cache stampedes —
  solved by the `CacheService` `get_or_set` + versioned invalidation.
- **Key enabler:** the event-driven design. Every write already emits an event, so
  read models, search indexes, and caches update off the bus rather than by
  polling.

## 10,000 customers (hyperscale)

- **Data:** hundreds of millions of CRM records, millions of executions/day.
- **Infra:** multi-region, per-region datastore sets; tenant→shard→region map in
  config (config service already resolves per-tenant); Kafka per region;
  autoscaled stateless pods; per-tenant dedicated resources for the largest
  enterprise accounts (the "enterprise overlay" in `deploy/env`).
- **What holds:** the module boundaries mean the hottest subsystems (AI Control
  Plane, Execution OS) can be **extracted to independently-scaled services** using
  the manifests + event topics already defined — without touching the others.
- **What needs building:** the multi-region routing layer (P3 improvement) and
  per-datastore operational tooling.

## Scaling summary

| Dimension | Mechanism (already designed) | Status |
|---|---|---|
| Stateless compute | Pods behind a Service + HPA | ✅ manifest ready |
| Tenant sharding | Everything keyed on `tenant_id` | ✅ model ready · routing to build |
| Async execution | Handler registry + event bus | 🟠 bind Kafka + workers |
| Read scale | Event-driven read models / CQRS | 🟠 foundation ready |
| Cache | Unified `CacheService`, versioned, isolated | ✅ ready · migrate legacy caches |
| Per-tenant limits | Billing + rate + resource managers | ✅ ready |
| Independent scaling | Module extraction via manifests | ✅ boundaries ready |

**Verdict:** the architecture scales to 10,000 customers without redesign. The
path from here is *binding and operational* work (datastores, broker, workers,
regions), each of which the interfaces and boundaries already accommodate.
