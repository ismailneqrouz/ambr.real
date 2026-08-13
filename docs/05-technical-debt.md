# 5. Technical debt report

Honest inventory. "Debt" here means deliberate simplifications taken to keep the
architecture buildable and testable as a reference implementation — each has a
clear payoff path. Severity: 🔴 blocks production · 🟠 fix before scale · 🟡 quality.

## 🔴 Blocking (must clear before production)

| # | Debt | Where | Payoff path |
|---|---|---|---|
| 1 | **In-memory persistence** — all data lives in `InMemoryStore`; a restart loses everything | `repositories/base.py`, every `*_repository.py` | Implement the Postgres/Neo4j/vector/object adapters (interfaced in `repositories/adapters/`); bind in `bootstrap.py`. |
| 2 | **Synchronous event bus & execution** — handlers run in-request; a slow handler blocks the response | `events/bus.py`, `execution_os/manager` | Bind Kafka (`events/brokers.py`); move dispatch to a worker pool. |
| 3 | **Reference-grade secret crypto** — `HmacStreamEncryptor` is a real construction but not AES-GCM/FIPS | `platform/secrets/encryptor.py` | Implement an AES-GCM / KMS `Encryptor` (interface exists); add key rotation. |

## 🟠 Fix before scale

| # | Debt | Where | Payoff path |
|---|---|---|---|
| 4 | **Three caches, two patterns** — Phase 3 context cache + Phase 6 intel cache predate the unified Phase 8 `CacheService` | `context_engine/cache`, `sales_intelligence/core/cache` | Migrate both onto `platform/cache`. |
| 5 | **O(n) list-then-filter repositories** — in-memory repos scan the collection per query | `TenantScopedRepository.list` | Disappears with indexed SQL; until then, fine at reference scale. |
| 6 | **System-principal resume** — the Execution OS resumes approved work under a full-permission system actor | `execution_os/manager/execution_manager._system_ctx` | Capture the original approver's scoped permissions, or a narrower service role. |
| 7 | **Local lexical embedder** — semantic search is lexical, not neural | `context_engine/embeddings` | Swap for a provider model behind `EmbeddingProvider`. |

## 🟡 Quality / DX

| # | Debt | Where | Payoff path |
|---|---|---|---|
| 8 | **Frontend defaults to mocks** — `NEXT_PUBLIC_AMBR_USE_MOCKS=true` by default | `frontend/src/lib/api/client.ts` | Flip default once backend is deployed; the live path already exists. |
| 9 | **Frontend test coverage is representative** — logic + one component test, not the full a11y/responsive matrix | `frontend/src/**/*.test.*` | Expand RTL coverage; add Playwright e2e. |
| 10 | **A few `# noqa: BLE001` broad excepts** — deliberate isolation of handler/subscriber failures | events, jobs, result processor | Narrow to expected exception types as they're catalogued. |
| 11 | **`platform/` dir name shadows Python's stdlib `platform`** — safe (always imported as `backend.platform`) but worth noting | `backend/platform/` | Rename to `enterprise` if it ever causes confusion; not required. |
| 12 | **No DB migrations yet** (nothing to migrate) | — | Add Alembic when the SQL schema lands. |

## What is NOT debt (deliberate, correct)

- No AI reasoning / no workflow engine inside AMBR — architectural principle.
- Null CrewAI/Temporal connectors — the boundary is intentional; real transports
  swap in without touching the pipeline.
- The append-only history + versioned records — event-sourcing foundation, not
  debt.

## Debt trend

Debt went **down** across Phases 6–8 (consolidations in #4/#7/dedup) even as scope
grew. The dangerous kind — inconsistent patterns, hidden coupling, god objects —
is essentially absent, because the SDK + repository discipline prevents it
structurally.
