# AMBR Architecture

This document describes the layered design of the AMBR kernel and the rules that
keep it **modular, isolated, and replaceable**.

## The request flow

```
                         FRONTEND (Next.js)
                              │  typed API services only
                              ▼
                        API GATEWAY  (FastAPI)
                              │  request-id · timestamp · versioning
                              ▼
                   REQUEST PROCESSING PIPELINE  (middleware)
                              │  rate-limit · compression · logging
                              ▼
                     AUTHENTICATION LAYER   (bearer token → context)
                              ▼
                     AUTHORIZATION LAYER    (RBAC permission gate)
                              ▼
                     CONTEXT FOUNDATION     (identity + config + features bundle)
                              ▼
                       DOMAIN SERVICES      (identity, sessions, execution, …)
                              ▼
                       EVENT SYSTEM         (publish domain events)
                              ▼
                     MEMORY FOUNDATION      (durable, permission-gated)
                              ▼
              EXTERNAL AI CONTROL PLANE     (CrewAI · Temporal clients)
                              ▼
                     STORAGE ABSTRACTION    (repositories → adapters)

           every sensitive step also →  AUDIT EVENT
```

The concrete request flow, e.g. executing an AI campaign:

```
Frontend request
  → API Gateway            (assigns request_id, timestamp)
  → Authentication         (rebuilds RequestContext from bearer token)
  → Workspace binding      (verifies membership from X-Workspace-ID)
  → Permission check       (can_execute_agents)   → reject → 403
  → Feature flag check     (ai_calls enabled?)     → reject → 403
  → Config limits          (ai.enabled, per-run limit)
  → ExecutionService       → CrewAI dispatch (external)
  → Event published        (agent_execution.started)
  → Audit recorded         (agent.executed)
  → Response
```

## The dependency rule

Dependencies point **inward**. `core` (context, config, errors, logging, ids)
depends on nothing. Models depend on core. Repositories depend on models.
Services depend on repositories + other services. The SDK depends on services.
The API depends on the SDK. Nothing lower imports something higher.

```
core ← models ← repositories ← services ← sdk ← api
                                    ↑
                              events / security / integrations
```

This is why the kernel is testable without a web framework and why storage can
be swapped without touching business logic.

## The RequestContext — the spine of isolation

`core/context.py::RequestContext` is an immutable, request-scoped object carrying
`request_id`, `tenant_id`, `organization_id`, `workspace_id`, the authenticated
`Actor`, the resolved `permissions`, and the optional `session_id`.

- Repositories **refuse to run** without it (`require_tenant`/`require_workspace`).
- It is the **only** source of tenant/workspace identity — nothing reads those
  from headers, globals, or arguments directly.
- Deriving a narrower context (switching workspace) produces a new immutable
  copy; a service can never accidentally mutate the tenant mid-request.

## Multi-tenancy & isolation

Every customer-owned entity extends `TenantScopedEntity` (tenant_id,
organization_id, workspace_id, created_by, timestamps, visibility, permissions).
`TenantScopedRepository` enforces, on every operation:

- **create** stamps scope from the trusted context and rejects mismatches.
- **reads** filter by tenant (+ workspace); an out-of-scope id returns "not
  found" rather than leaking existence.
- **cross-boundary access** raises `TenantIsolationError` (logged at high
  severity — it means an isolation check caught the impossible).

The in-memory adapters are the **reference implementation**. Real adapters
(Postgres RLS, Neo4j tenant-tagged nodes, per-namespace vectors, tenant-prefixed
Redis keys, tenant/workspace object prefixes) must reproduce these guarantees.

## The internal SDK

`sdk.auth · sdk.permissions · sdk.config · sdk.events · sdk.audit · sdk.context ·
sdk.memory · sdk.storage · sdk.notifications · sdk.execution · sdk.identity ·
sdk.sessions · sdk.features`

Services never import each other for use across the app boundary — they go
through the SDK. This gives AMBR one internal vocabulary, keeps services
swappable behind a namespace, and means new services join by adding a namespace
rather than rewiring callers.

## Events vs. Audit

Both are produced for sensitive actions, but they serve different readers:

- **Events** *drive* the system — consumed by workers and downstream services;
  fan out to Kafka/RabbitMQ/Redis Streams at scale.
- **Audit records** are a compliance-grade, human-readable trail with
  before/after values and a reason.

## Scaling path (1 → 10,000 tenants)

| Concern | Foundation phase | At scale |
|---|---|---|
| Relational data | in-memory adapter | Postgres + Row-Level Security per tenant |
| Graph (org, accounts, agent DAGs) | in-memory | Neo4j, tenant-tagged / per-tenant DBs |
| Memory / retrieval | in-memory namespaces | Vector DB, per-(tenant,workspace) namespace |
| Cache / rate limits | in-memory counters | Redis, tenant-prefixed keys |
| Large artifacts | n/a | Object storage, tenant/workspace prefixes + signed URLs |
| Events | synchronous in-process bus | Kafka partitioned by tenant_id |
| Config / flags | layered in-memory | backed by Postgres/Redis, same API |

Every one of these is a binding change in `bootstrap.py`. No service code changes.

## What AMBR deliberately does NOT do

- No internal AI agents or fake reasoning — agents are external (CrewAI).
- No embedded workflow engine — execution is external (Temporal).
- No frontend-to-database access — the gateway + SDK are the only path.
- No hardcoded business rules — configuration + feature flags own them.
- No god-object backend — each concern is its own module behind an interface.

---

# Phase 4 — AI Control Plane

AMBR is to AI execution what Kubernetes is to containers: it **manages** the
work, it does not **perform** it. CrewAI performs reasoning; Temporal performs
durable workflow orchestration; AMBR governs both. Nothing bypasses the control
plane — every AI execution passes through one gateway.

## The single execution pipeline

```
Frontend
  → API Gateway (/api/v1/ai/executions)
  → Agent Execution Gateway
      1. permission        (can_start_executions)
      2. agent validation  (registered? usable in this workspace?)
      3. tool validation   (registered + active + allowed for the agent)
      4. budget            (CostService: daily budget remaining?)
      5. resource / rate   (ResourceManager: concurrency headroom?)
      6. policy            (PolicyEngine: permissions, tools, model, budget, rate)
      7. approval          (ApprovalEngine: pause at WAITING if required)
      8. Temporal workflow (TemporalConnector.start_workflow)
      9. AI Execution Package  ← context ∩ Context Firewall
     10. CrewAI             (CrewAIConnector.run — one package in, one result out)
     11. result validation (ResultProcessor: schema, confidence, policy, business)
     12. store             (validated fields → CRM/memory via injected sinks only)
     13. events + telemetry + cost + learning signal
     14. realtime          (RealtimeHub → WebSocket → frontend)
  → response
```

If any gate fails, the execution never reaches CrewAI. The execution's state
moves through the reusable execution state machine (CREATED → QUEUED →
VALIDATING → WAITING → RUNNING → COMPLETED/FAILED/CANCELLED/TIMEOUT), and every
transition publishes an event.

## Boundaries and guarantees

- **Agents & tools are metadata.** The registries store descriptions —
  capabilities, required context, allowed tools, limits, health — never
  implementations. CrewAI owns the implementations; AMBR owns the governance.
- **The Context Firewall is the last line before the boundary.** Raw context is
  reduced to only the keys an agent declared it needs (least privilege), PII is
  redacted unless policy permits, and the data-access scope is stamped — then and
  only then does the context enter the AI Execution Package.
- **Nothing raw touches the CRM.** CrewAI output runs the Result Processor
  (schema → confidence → policy → business validation) and produces a quality
  assessment. Side effects apply only for `approved` results, and only through
  the existing SDK domain services (injected as sinks), never by mutating storage
  directly.
- **Isolation holds at the AI layer too.** Executions, agents, tools, approvals,
  cost ledgers, and realtime connections are all tenant/workspace scoped — an
  execution, its workflow, its cost, and its events can never cross a boundary.
- **Simulated, not faked.** In this phase the Temporal and CrewAI connectors are
  no-network simulations that still exercise the entire pipeline. Swapping in the
  real SDK transports changes only the connector files.

## SDK surface (the internal language, extended)

`sdk.ai.executions.start/get/list/cancel/pause/retry/approve/reject`,
`sdk.ai.agents`, `sdk.ai.tools`, `sdk.ai.workflow`, `sdk.ai.cost`,
`sdk.ai.health`, `sdk.ai.policy`, `sdk.ai.learning`, `sdk.ai.approvals`,
`sdk.ai.resources`, `sdk.ai.telemetry` — with the most-used namespaces aliased at
the top level (`sdk.agents`, `sdk.tools`, `sdk.cost`, `sdk.health`, …).

---

# Phase 3 — Context & Memory Engine

The layer between Phase 2 (business data) and Phase 4 (AI execution). It turns raw
CRM records into **grounded, retrievable context** an external agent can reason
over — while AMBR itself does no reasoning.

## What it assembles

```
ContextBuilder.build(lead X)
  ├─ subject          resolve the entity → compact summary        (domain SDK)
  ├─ business graph   BFS over relationships → company, contacts, deals  (GraphService)
  ├─ timeline         recent lifecycle events for the entity       (Phase 2 timeline)
  ├─ memories         recall-by-relevance semantic memories        (MemoryFoundation)
  └─ knowledge        top knowledge docs by similarity             (KnowledgeSearch)
     → GroundedContext  (cached, event-invalidated)
     → AIRequestBuilder shapes it into agent-keyed grounding
     → Phase 4 Context Firewall narrows + redacts
     → AIExecutionPackage → CrewAI
```

## Honest core: the embedder

Semantic recall/search need vectors. The default `LocalHashingEmbedder` is a
**deterministic, dependency-free lexical vectorizer** (md5 feature-hashing over
word unigrams+bigrams, L2-normalized). It is explicitly *not* a neural model and
*not* "AI" — similarity reflects shared vocabulary, which is enough to ground and
retrieve at foundation scale. A real embedding model implements the same
`EmbeddingProvider` interface and, per Phase 4, would be brokered as a registered
external Tool. This keeps the "no fake AI" rule intact while giving real,
working semantic search.

## Abstractions and isolation

- **Vector Abstraction** — `InMemoryVectorStore` (exact cosine search) behind the
  `VectorStore` interface; namespaced `tenant:workspace:collection` so a query can
  never surface another tenant's vectors. External ANN backends (Pinecone/Qdrant/
  pgvector) implement the same interface.
- **Semantic Memory** vs **working memory** — Phase 3's `MemoryFoundation` is
  long-term, embedded, recalled by relevance; Phase 1's `MemoryService` is the
  working key-value store. Distinct concepts, both permission-gated.
- **Graph Abstraction** — a query surface (neighbors, subgraph) over the Phase 2
  `RelationshipEngine`, mapping to Neo4j later. Tenant/workspace scoped.
- **Context Cache** — assembled context is cached per `(tenant, workspace, entity)`
  with a TTL and **invalidated by the event bus** whenever that entity changes, so
  a cached context is never stale after a write (and `context.*` events are
  ignored to avoid self-invalidation).

## Feeding Phase 4

The Phase 4 gateway asks the `AIRequestBuilder` for grounded context whenever an
execution is tied to a business entity (lead/company/deal/campaign); otherwise it
falls back to the base identity bundle. Either way the Context Firewall runs
before the context is packaged — Phase 3 assembles, Phase 4 governs the boundary.

---

# Phase 5 — Business Execution OS

Everything in AMBR becomes an execution. Where Phase 4 governs *AI* executions,
Phase 5 is the operating system for *every* business action — import, enrich,
campaign, proposal, approval, CRM update, notification. It decides WHEN / WHAT /
WHY to run; it does not reason (CrewAI) and does not run workflows (Temporal).

## The universal execution flow

```
API / Automation / Schedule
  → Execution Manager.create
      1. permission            (can_create_executions)
      2. idempotency           (return existing on repeated key)
      3. route to queue        (QueueService: ai/crm/notification/…)
      4. priority score        (PriorityEngine: band + lead score, deal value, tier, deadline)
      5. branch:
           requires approval?  → WAITING_APPROVAL  (ApprovalCenter, snapshot "before_approval")
           deps unmet?         → BLOCKED           (DependencyEngine)
           else                → QUEUED → dispatch
  → dispatch
      resource admission       (ResourceScheduler: throttle at capacity)
      → RUNNING
      → HandlerRegistry[type]  (the doing: AI→Phase 4, CRM→Phase 2, notify→center)
      → COMPLETED | FAILED→retry(backoff) | (unblock dependents)
  → every step: history (append-only) + status event + optimistic-locking save
  → realtime (WebSocket) → frontend
```

If it fails, the RetryManager decides retry vs. terminal failure. On completion,
blocked dependents are re-evaluated and dispatched. Approvals and human tasks are
event-driven: completing them publishes an event the manager subscribes to, which
resumes the paused execution under a system principal.

## "Everything is an execution"

The `HandlerRegistry` is the seam that makes this real. Each `execution_type` maps
to a handler that performs the work by delegating:

| execution_type | handler dispatches to |
|---|---|
| `ai.agent` | Phase 4 AI Control Plane (`sdk.ai.executions.start`) |
| `crm.update_lead`, `lead.import` | Phase 2 domain services |
| `notification.send` | Notification Center |
| `generic` / new types | registered handler — no manager change |

New capabilities become new handlers; the manager, queues, priority, dependency,
approval, history, and metrics machinery are all reused unchanged.

## Automation: WHEN / WHAT / WHY

- **Trigger Engine** subscribes to the bus; a matching domain event runs the
  workspace's event-triggered automations. Facts are the event payload enriched
  with the entity's fields, so **Rule Engine** conditions (AND/OR/NOT/nested) can
  reference `lead_score`, `stage`, etc. Cascade-safe: `system`-actor events (work
  the OS itself ran) don't re-trigger automations.
- **Automation Engine** materializes an automation's steps into a chain of
  executions (sequential steps linked by dependencies, approval steps paused).
- **Templates** are pure-data blueprints (new-lead pipeline, inbound lead, meeting
  follow-up, onboarding, re-engagement) instantiated into real automations.

## Traceability & event-sourcing compatibility

Every execution is traceable end to end — API request → Execution Manager →
handler → events → append-only history + snapshots → WebSocket → frontend. History
is never overwritten, snapshots capture labeled checkpoints (before/after
approval, after retry, final), and the Recovery Engine re-queues interrupted
(RUNNING) executions so work resumes after a crash. Optimistic-locking saves
(`save_versioned`) make concurrent lifecycle transitions safe.

## What Phase 5 deliberately does NOT do

- No workflow execution — Temporal runs durable workflows; the OS starts/tracks.
- No reasoning — CrewAI reasons; handlers dispatch, they don't decide business logic.
- No new isolation model — executions, automations, approvals, and notifications
  are all tenant/workspace scoped through the same repository guarantees.

---

# Phase 6 — Sales Intelligence Platform

AMBR becomes the permanent, versioned, trusted **intelligence backbone**. CrewAI
generates intelligence; AMBR stores, organizes, validates, versions, connects,
serves, and visualizes it. Every research agent uses one contract:

```
context = get_context(subject)        # "give me the current context"  → UnifiedIntelligence
... agent researches externally ...
submit_results(request, updates)      # "store these validated updates" → validate + merge + version
```

## The leverage point: one shared primitive

The spec lists ~30 "engines". Structurally most are the same thing — *a versioned,
confidence-scored, timeline-tracked container of intelligence about an entity that
agents populate*. So Phase 6 is built on ONE primitive, `IntelligenceStore`, keyed
by `(subject_type, subject_id, intelligence_type)`:

```
IntelligenceStore.put(...)  → create-or-version:
    append RecordVersion · bump version · update freshness/confidence · (merge?)
    → event  +  timeline entry on the subject's OWN Phase 2 timeline
```

Profiles (`profile.*`), scores (`score.*`), predictions (`prediction.*`),
recommendations (`recommendation.*`), and the company/contact/market/competitive/
footprint facets are all thin typed wrappers — no duplicated storage/versioning
code. This is the Part 22 "reduce duplication / shared services" improvement made
concrete. Signals, buying committees, network discovery, and the research
orchestrator are the pieces with genuinely different shapes and get their own
services.

## Honesty rule preserved

AMBR performs no reasoning and fabricates no intelligence. The *only* computation
in this phase is `ScoringEngine.compute_composite` — a transparent, deterministic
weighted average over already-stored component scores, labeled `source="derived"`
with its formula in `calculation_source`. Everything else is stored exactly as an
external agent (or an enrichment import) supplied it, tagged with source and
verification status.

## Reuse over rebuild

- **Relationships** → the Phase 2 `RelationshipEngine` (buying-committee members
  and discovered connections are written there; the stakeholder graph is
  Neo4j-ready).
- **Timeline** → the Phase 2 `TimelineService` (intelligence updates appear inline
  with the entity's business history — no separate timeline system).
- **Graph traversal** → the Phase 3 `GraphService` (unified intelligence and
  network discovery pull neighbors from it).
- **Research dispatch** → the Phase 5 Execution OS (a research request can spawn an
  `ai.agent` execution that bridges to the Phase 4 control plane).
- **Cache invalidation** → the same event-bus pattern as the Phase 3 context cache.

## Unified intelligence + isolation

`UnifiedIntelligenceService.get(subject)` assembles every facet — signals,
profiles, scores, predictions, recommendations, buying committee, company/
competitive/footprint intelligence, relationship neighbors, plus confidence and
freshness roll-ups — from one scoped store query, and caches it (version-aware,
event-invalidated). Every record, signal, committee, and cache entry is
tenant/workspace scoped through the same repository guarantees as every prior
phase: intelligence can never cross a boundary.

---

# Phase 7 — Enterprise Presentation Layer

The frontend becomes the *visual operating system* of AMBR — it exposes every
backend capability from Phases 1–6 while remaining pure presentation. The
architectural line is absolute: **no business logic on the client**. The frontend
reflects backend-resolved permissions and data; it never decides them.

## The presentation contract

```
Component → typed API service (lib/api/*-services) → API client → gateway
Component → usePermissions()   → reflects me.permissions (backend-resolved)
Component → useRealtime()       → one app-wide WebSocket (RealtimeProvider)
Component → sdk.ui.*            → global UI bus → CommandPalette / Toaster
```

A hidden button is a UX convenience, not a security boundary: the API re-checks
every request, so a forged call from a role that shouldn't see the button still
fails server-side. `<Can permission="…">` and the permission-filtered sidebar and
command palette are all driven by the same `me.permissions` set.

## One realtime connection, many consumers

`RealtimeProvider` opens a single WebSocket for the whole authenticated app,
tracks connection status (shown in the header), keeps a rolling event log, and
fans events out to `useRealtimeEvent(prefix, handler)` subscribers. The dashboard
activity widget, the AI activity feed, and the notification badge all consume this
one connection — no page opens its own socket, and nothing polls.

## Command palette + unified search

⌘K opens a fuzzy palette over commands, navigation, and entities, filtered by
permission and fully keyboard-driven. `lib/search.ts` is a dependency-free
subsequence matcher (contiguous matches rank highest; consecutive-character
streaks are rewarded) over a client-side index; the Phase 3 semantic search
endpoint plugs in here later for meaning-based results.

## Consolidation (Part 25)

- Four near-identical section navs (Sales / AI / Ops / Intelligence) collapsed to
  one `SectionNav` — each section is now a five-line tab list.
- The per-page WebSocket in the AI activity feed was removed; it reads the shared
  `RealtimeProvider`.
- Cross-cutting UI actions (toasts, opening the palette, workspace switch) go
  through a small frontend SDK + UI bus, so any component — or non-React code —
  can trigger them without prop-drilling.
- Design primitives live in one module (`components/ui.tsx`): `Button`,
  `StatusBadge` (replacing per-section badge variants), `Skeleton`, `EmptyState`,
  `MetricCard`, `ProgressBar`, alongside the existing `Card`/`Stat`/`Badge`.

## Scale posture

Routes are code-split per page by the Next.js App Router (40 routes, ~90–110 kB
first-load JS each). New modules are added by dropping a route + a typed service;
the shell, permissions, realtime, palette, and design system are all shared. The
architecture supports hundreds of modules and large multi-team workspaces without
redesign — every screen is a thin, permission-aware, realtime view over the
backend it already has.

---

# Phase 8 — Enterprise Platform

The final architecture phase turns AMBR from a working platform into an
enterprise-grade SaaS. It adds the production-shaped services that were missing —
observability, unified caching, secrets, billing, data protection, enterprise
search, background jobs, and platform-wide health/analytics — and makes the
module boundaries explicit so a microservice split is possible without redesign.

The platform layer is built **last** in the composition root, so it can observe
and administer everything beneath it, and it reuses existing subsystems (the
Phase 4 health monitor, the Phase 2/3/5/6 SDK facades) rather than duplicating
them.

## Observability (OpenTelemetry-shaped)

```
request → ObservabilityMiddleware
            open root span (trace_id = correlation id)
            → RequestContext → handler (nested spans)
            record http_requests_total + http_request_duration_ms
            → X-Trace-ID response header
```

`Tracer` mirrors the OpenTelemetry span model (trace/span ids, parent/child,
attributes, status); the in-memory ring collector is swapped for an OTLP exporter
in production with no call-site changes. `MetricsRegistry` (counters/gauges/
histograms) exports Prometheus text at `/metrics`.

## The unified cache (Part 1/8/22 consolidation)

One `CacheService` with seven named layers (request → frontend). Every key is
namespaced `layer:tenant:workspace:version:key`, so isolation is structural and
whole-layer invalidation is O(1) (bump the version tag). Hit/miss ratios feed the
metrics registry. This is the shared primitive the Phase 3 context cache and
Phase 6 intelligence cache migrate onto — the same "extract shared services"
discipline applied to every prior phase.

## Secrets: never to the frontend

`SecretService` stores provider keys encrypted at rest via a pluggable
`Encryptor` (a real stdlib encrypt-then-MAC construction by default; AES-GCM/KMS
in production). The API returns only redacted metadata (provider, scope, last-4);
plaintext is decryptable solely by trusted server-side callers under
`can_manage_secrets`, and every reveal is audited. There is deliberately no reveal
endpoint.

## Microservice-ready boundaries (Part 2)

`platform/modules.py` declares a `ModuleManifest` per module — responsibilities,
`depends_on`, event topics published/consumed, API prefix. The dependency graph
(deliverable #3) is *generated* from it and served at `/api/v1/admin/modules/
graph`. Because each module's inbound coupling is a named dependency list and its
outbound coupling is an event prefix, extracting one to a service is mechanical:
lift the module + manifest + API prefix + topics; replace in-process SDK calls
with HTTP/gRPC. No business logic changes.

## What "production ready" means here

The architecture is ready; the deployment binds the external adapters. Every
platform service is real, isolated, and tested against the same in-memory
reference store as every prior phase. Promoting to Postgres/Neo4j/Redis/vector/
object + Kafka is wiring in `bootstrap.py` behind interfaces that already exist —
the property Phase 8 was asked to prove. The full assessment lives in `docs/`
(architecture review, tech debt, scalability, security, production readiness).
