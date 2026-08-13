# 4. Suggested improvements for future phases

Ordered by leverage. None of these implement AI agents — that stays external
(CrewAI). These are platform/infrastructure improvements.

## P0 — required before any real customer

1. **Implement the external storage adapters.** Postgres (with Row-Level Security
   per tenant as defense-in-depth alongside the app-layer isolation), Redis (cache
   + rate-limit counters), Neo4j (relationship/stakeholder graph), a vector DB
   (pgvector/Qdrant for memory + knowledge), object storage (recordings, exports).
   All are interfaced in `repositories/adapters/` and the Phase 3/8 abstractions;
   this is binding work in `bootstrap.py`, not redesign.
2. **Durable event bus.** Bind the Kafka adapter (`events/brokers.py`), partition
   by `tenant_id`. Move execution dispatch to a worker pool reading the bus, so
   `ExecutionManager` stops running handlers synchronously in-request.
3. **Real crypto for secrets & KMS.** Replace `HmacStreamEncryptor` with AES-GCM /
   a cloud KMS-backed `Encryptor` (the interface already exists). Add token
   rotation scheduling via the job registry.

## P1 — hardening & correctness

4. **Migrate the two legacy caches** (Phase 3 context cache, Phase 6 intelligence
   cache) onto the unified Phase 8 `CacheService` so all caching shares one TTL /
   versioning / metrics / isolation implementation.
5. **CQRS read models.** The analytics/metrics/search aggregators recompute on
   read. Introduce materialized read models updated by event consumers (the event
   sourcing foundation — append-only history — is already there).
6. **Idempotency across all mutating APIs.** Execution create already supports
   `idempotency_key`; extend the pattern to domain writes and integration calls.
7. **Signed URLs + object storage** for large artifacts (call recordings,
   generated video, exports) — the seam exists in the object-storage adapter.

## P2 — scale & DX

8. **Real embedding + vector search.** Swap the local lexical embedder for a
   provider model (brokered as a registered Tool) behind the existing
   `EmbeddingProvider` interface; move ANN search to the vector DB.
9. **OTLP exporter.** The tracer/metrics are OpenTelemetry-shaped; wire a real
   OTLP exporter + a Grafana/Datadog dashboard set.
10. **Code generation / scaffolding CLI** (Part 21). A generator that stamps a new
    domain (model → repository → service → SDK namespace → router → tests) from the
    established template — the pattern is uniform enough to automate.
11. **GraphQL gateway** (optional) over the same SDK, for partners who prefer it.
12. **Backup/restore tooling** wired to the adapters (see production readiness):
    scheduled dumps, point-in-time recovery, per-datastore restore runbooks.

## P3 — product platform (still no agents)

13. **Integration marketplace** — turn the integration platform into installable,
    per-workspace connectors with OAuth flows, using the secret service.
14. **Visual automation builder** — the Phase 5 automation graph model
    (`AutomationNode`/`AutomationEdge`) is ready; build the drag-and-drop UI.
15. **Multi-region** — the tenant→shard mapping is a config concern; add a routing
    layer once Postgres/Redis are per-region.

## Explicitly out of scope (by design, forever)

Building AI agents, prompt reasoning, or a workflow engine inside AMBR. CrewAI
reasons; Temporal orchestrates; AMBR remains the operating system.
