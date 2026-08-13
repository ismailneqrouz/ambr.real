# 1. Architecture review

A complete review of the AMBR codebase after Phase 8. Verdict up front:
**structurally sound, consistently applied, and genuinely modular.** The same
patterns hold from Phase 1 to Phase 8 — that consistency is the codebase's
biggest asset. What's missing is production *bindings* (real datastores), not
production *architecture*.

## Layering (Clean Architecture — holds)

Dependencies point inward and are never violated:

```
core ← models ← repositories ← services ← sdk ← api
                                   ↑
                     events · security · integrations
```

- **`core`** (context, config, errors, logging, ids) depends on nothing. This is
  why the kernel is testable with zero web framework — 119 backend tests run
  against the SDK/services, not HTTP.
- **`RequestContext`** is the spine: immutable, request-scoped, the single source
  of tenant/workspace/actor/permissions. Nothing reads identity from headers or
  globals. Deriving a narrower scope produces a new immutable copy.
- **Repositories** enforce isolation, not convention: `TenantScopedRepository`
  stamps scope on write, filters on read, and returns "not found" (never leaks
  existence) across tenants. Every phase's data rides this — CRM, executions,
  intelligence, secrets.
- **The SDK** is the internal vocabulary. Services never import each other across
  the app boundary; they go through `sdk.*` namespaces. New subsystems join by
  adding a namespace, not rewiring callers. Eight phases added eight groupings
  (`sdk.domains`, `sdk.ai`, `sdk.exec_os`, `sdk.intel`, `sdk.platform`, …) with no
  churn to existing ones.

## Consistency (the strongest signal)

Every domain follows the same shape: model → repository → service → SDK namespace
→ API router → tests. The Phase 2 `StateMachine` engine governs lead/deal
lifecycles *and* execution lifecycles (Phase 4/5) *and* intelligence records
implicitly. The Phase 2 `TenantScopedRepository`, `TimelineService`, and
`RelationshipEngine` are reused by Phases 3, 5, and 6 rather than duplicated. The
event bus + audit pattern is identical everywhere.

## Deduplication done (Part 1 / 22)

Real consolidation, not cosmetic:

- **Phase 6** collapsed ~15 spec "engines" onto one `IntelligenceStore` primitive.
- **Phase 7** merged four near-identical section navs into one `SectionNav`,
  removed a duplicate frontend WebSocket, and unified badge variants into
  `StatusBadge`.
- **Phase 8** introduced a shared `CacheService` (the Phase 3 context cache and
  Phase 6 intelligence cache should migrate onto it — see tech debt), and made
  module boundaries explicit data (`platform/modules.py`).

## What each area looks like

| Area | State | Notes |
|---|---|---|
| Backend kernel | Excellent | Clean layering, immutable context, isolation-by-construction. |
| CRM domain | Excellent | 11 services on one `DomainService` base; state machines; events. |
| Context/Memory | Good | Honest local embedder; real vector abstraction; graph over relationships. |
| AI Control Plane | Excellent | Single gateway; every execution passes permission→budget→policy→firewall. |
| Execution OS | Excellent | Handler registry ("everything is an execution"); optimistic locking. |
| Sales Intelligence | Good | One versioned store; honest derived-only computation. |
| Platform (Phase 8) | Good | Observability/cache/secrets/billing/search real and tested. |
| Frontend | Good | Permission-aware, realtime, command palette; mock-driven by default. |
| SDK | Excellent | One vocabulary; every phase is a namespace; nothing bypasses it. |

## Weaknesses (see companion docs)

1. **Persistence is in-memory.** The single biggest gap; adapters are interfaced
   but not implemented. (Tech debt #1, Production readiness.)
2. **Synchronous event bus + execution.** Correct and testable, but real scale
   needs a broker + worker pool (both are interfaced). (Scalability.)
3. **Two caches predate the unified one.** Migrate Phase 3/6 caches onto
   `CacheService`. (Tech debt #2.)
4. **Frontend defaults to mocks.** Real wiring exists (`NEXT_PUBLIC_AMBR_USE_MOCKS`
   =false); test coverage there is representative, not exhaustive.

## Bottom line

The architecture is the kind you can hand to a new team and they can extend
safely, because the rules are enforced by types and repositories rather than by
discipline. It is ready to receive external CrewAI agents and Temporal workflows
without redesign — the boundaries (`AIControlPlane`, connectors, `ExecutionOS`
handlers) were built for exactly that.
