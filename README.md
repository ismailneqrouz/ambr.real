# AMBR — Autonomous Multi-Brain Revenue

An enterprise **AI Sales Operating System**. AMBR is the **control plane** that
connects a frontend, a multi-tenant backend kernel, context, data, and memory to
**external** AI agents (CrewAI) and **external** workflow execution (Temporal.io).

> AMBR does **not** implement AI reasoning or run agents itself. Agents live
> outside AMBR (CrewAI); durable workflow execution lives outside AMBR
> (Temporal). AMBR governs, contextualizes, dispatches, and tracks.

This repository spans eight delivered phases: the **backend kernel** (Phase 1),
the **CRM / domain operating system** (Phase 2), the **Context & Memory engine**
(Phase 3), the **AI Control Plane** (Phase 4), the **Business Execution OS**
(Phase 5), the **Sales Intelligence Platform** (Phase 6), the **enterprise
Presentation Layer** (Phase 7), and the **Enterprise Platform** — observability,
security, scalability (Phase 8). 119 backend tests + 14 frontend tests pass; the
Next.js frontend builds all 45 routes. Phase 8 engineering deliverables (full
architecture review, module map, dependency graph, tech-debt, scalability &
security assessments, production-readiness checklist) live in [docs/](docs/).

---

## Phase 1 — Backend kernel

| Capability | Status |
|---|---|
| Multi-tenant foundation (tenant / org / workspace / user isolation) | ✅ |
| API gateway + request pipeline (request-id, auth, rate-limit, errors, versioning) | ✅ |
| Identity service (users, orgs, workspaces, teams, roles) | ✅ |
| Granular RBAC permission system (+ ABAC seam) | ✅ |
| Session isolation (temporary ≠ permanent memory) | ✅ |
| Hierarchical configuration service (global→tenant→workspace→user) | ✅ |
| Feature flag service (per-workspace / beta users) | ✅ |
| Audit system (who/what/when/where/old→new/reason) | ✅ |
| Event backbone (in-memory bus + Kafka/RabbitMQ/Redis-Streams adapters) | ✅ |
| Internal backend SDK (the internal language of AMBR) | ✅ |
| Storage abstraction (in-memory adapters + Postgres/Neo4j/Vector/Redis/Object adapters prepared) | ✅ |
| Frontend shell (auth, workspace selector, sidebar/header/user-menu/notifications) | ✅ |

## Phase 2 — Data & domain operating system

| Capability | Status |
|---|---|
| Domain foundation: DomainEntity (version/status/metadata), state-machine engine, relationship engine, data-quality value objects | ✅ |
| 11 independent domain services: company, client, contact, lead, deal, campaign, communication, meeting, task, knowledge, timeline | ✅ |
| Universal timeline + analytics (read-only aggregation) | ✅ |
| Per-domain lifecycles, events, validators, permissions | ✅ |
| Sales frontend section (dashboard, leads, companies, contacts, deals, pipeline, meetings, campaigns) | ✅ |

## Phase 3 — Context & Memory engine

> Turns raw CRM records into grounded, retrievable context an external agent can
> reason over — without AMBR doing any reasoning.

| Capability | Status |
|---|---|
| Vector Abstraction — real in-memory, tenant-scoped cosine store behind a swappable interface | ✅ |
| Embeddings — deterministic dependency-free local lexical vectorizer (real model plugs in via the same interface) | ✅ |
| Semantic Memory — long-term embedded memory with recall-by-relevance (distinct from Phase 1 working KV memory) | ✅ |
| Knowledge Foundation — index + semantic search over Phase 2 knowledge docs | ✅ |
| Graph Abstraction — neighbors / typed relations / bounded subgraph over the Phase 2 relationship engine | ✅ |
| Semantic Search — unified relevance search across memory + knowledge | ✅ |
| Context Cache — TTL cache of assembled context, event-invalidated on entity change | ✅ |
| Context Builder — assembles entity-grounded context (subject + graph + timeline + memories + knowledge) | ✅ |
| AI Request Builder — shapes grounded context into the grounding object the control plane firewalls & packages | ✅ |
| Feeds Phase 4: grounded context becomes the (firewalled) context in the AIExecutionPackage | ✅ |
| Frontend: AI Brain (semantic search + grounded-context view), Memory (recall/remember), Knowledge (semantic search) | ✅ |

## Phase 4 — AI Control Plane

> AMBR is to AI execution what Kubernetes is to containers: it manages the work,
> it does not perform it. CrewAI reasons; Temporal orchestrates; AMBR governs.

| Capability | Status |
|---|---|
| Agent Registry + Tool Registry (agents/tools are metadata, never implementation) | ✅ |
| Agent Execution Gateway — the single entry point; permission → budget → context → firewall → tools → agent → policy → approval → Temporal → CrewAI → validate → store → events → realtime | ✅ |
| Execution Registry + reusable execution state machine (11 states) | ✅ |
| AI Execution Package (the one standardized object CrewAI receives) | ✅ |
| Context Firewall (least-privilege context + PII redaction before it leaves AMBR) | ✅ |
| Temporal + CrewAI connectors (simulated boundary; real transport swap-in ready) | ✅ |
| Result Processor + Quality validation (nothing raw touches the CRM) | ✅ |
| Approval Engine, Policy Engine, Cost Service, Resource Manager, Health Monitor, Telemetry, Learning Pipeline | ✅ |
| Realtime WebSocket sync (execution/approval/health events pushed to the frontend) | ✅ |
| SDK extensions (`sdk.ai.*` + `sdk.agents/tools/cost/health/policy/learning`) | ✅ |
| AI Control Center frontend (executions, agent/tool registry, cost, health, approvals, live activity) | ✅ |
| Tests: agent registration, execution lifecycle, workflow, policy, budget, firewall, approvals, result validation, isolation | ✅ |

## Phase 5 — Business Execution OS

> Everything in AMBR becomes an execution. The OS decides WHEN / WHAT / WHY to
> run and dispatches the doing — AI work to Phase 4, CRM work to Phase 2. It does
> not reason (CrewAI) and does not run workflows (Temporal).

| Capability | Status |
|---|---|
| Universal execution model + Execution Manager (create→queue→validate→run→pause/resume→retry→complete→recover→archive) | ✅ |
| Reusable execution state machine (11 states), optimistic locking, idempotent create | ✅ |
| Handler registry — one handler per execution type ("everything is an execution"); bridges to Phase 4 AI + Phase 2 CRM | ✅ |
| Queue Service (11 named queues, live counts) + Priority Engine + Dependency Engine (sequential/parallel/blocking) | ✅ |
| Automation Engine + Rule Engine (AND/OR/NOT/nested) + Trigger Engine (event/schedule/manual/api/webhook) + Templates | ✅ |
| Approval Center (single/multi-step, role steps, escalation, history) + Human Tasks (pause/resume/decision) | ✅ |
| Notification Center (in-app/email/Slack/Teams/webhook/push/SMS) | ✅ |
| Execution History (append-only, never overwritten) + Snapshots (replayable) + Recovery Engine (resumable) | ✅ |
| Execution Search + Metrics + Resource Scheduler (throttling) + Retry Manager (backoff) + Scheduler (cron/interval/at) | ✅ |
| Realtime: the Phase 4 WebSocket now also forwards `execution.*` / `automation.*` / `approval.*` events | ✅ |
| SDK extensions (`sdk.exec_os.*` + `sdk.automation/scheduler/approvals/human_tasks`) | ✅ |
| Execution OS frontend (Execution Center, Executions + inspector, Queues, Automations + templates, Approvals, Metrics) | ✅ |
| Tests: lifecycle, queues, priority, dependencies, approvals, recovery, automation, rules, notifications, isolation | ✅ |

All five phases compose cleanly: Phase 2 provides the data, Phase 3 grounds it
into retrievable context, Phase 4 governs the external AI execution that consumes
it, and Phase 5 orchestrates every business action as an execution on top of all
of them. Every execution is traceable end to end: API request → Execution Manager
→ handler (AI control plane / domains) → events → history/snapshots → WebSocket →
frontend.

### Cross-phase design improvements (Phase 5)

Applied without breaking compatibility: optimistic-locking saves on executions
(`save_versioned`), idempotent create via `idempotency_key`, append-only history
for event-sourcing compatibility, interface-based handler injection so new
execution types need no manager changes, and the realtime hub generalized to
forward all control-plane + execution events.

## Phase 6 — Sales Intelligence Platform

> AMBR stores, organizes, validates, versions, connects, and serves every piece
> of sales intelligence. CrewAI generates it; AMBR is the permanent, versioned,
> trusted backbone hundreds of research agents read from and write back to.

| Capability | Status |
|---|---|
| Shared versioned `IntelligenceStore` — one primitive powers profiles, predictions, recommendations, company/contact/market/competitive/footprint, scores (Part 22: no duplication) | ✅ |
| Signal Collection Engine — unified pipeline (25+ sources, confidence/importance/freshness/verification) | ✅ |
| Scoring Engine — 14 score types + transparent *derived* composites (honest weighted math, never fabricated) | ✅ |
| Profile Engine — 13 versioned profile containers; Prediction + Recommendation engines (with outcome tracking) | ✅ |
| Buying Committee Engine — roles, influence/authority, unknown-member gaps, stakeholder graph into the relationship engine | ✅ |
| Network Discovery — mines existing CRM + graph for warm paths; records externally-evidenced connections | ✅ |
| Company/Contact/Market/Competitive intelligence + Digital Footprint (thin typed facets) | ✅ |
| Unified Intelligence — assembles every facet into one object ("give me the current context") + version-aware cache | ✅ |
| Research Orchestrator — coordinates CrewAI: queue → get_context → validate → merge (versioned) → events | ✅ |
| SDK (`sdk.intel.*` + `sdk.intelligence/signals/relationships/buying_committee/predictions/profiles/company/market/research`) | ✅ |
| Intelligence frontend (dashboard, entity viewer with score cards + confidence, signals timeline, buying committee, relationship graph, research status) | ✅ |
| Tests: signals, versioning, composite scoring, buying committee, unified context, research round-trip, isolation, cache | ✅ |

Every facet is versioned (history is never overwritten), confidence-scored,
timeline-tracked on the subject's own Phase 2 timeline, and reachable through one
unified object. The research contract is exactly what the spec asks for: an agent
calls `get_context(subject)` to read, and `submit_results(request, updates)` to
write validated intelligence back — AMBR validates, merges, and versions it.

### Cross-phase design improvements (Phase 6)

Reduced duplication by collapsing ~15 spec "engines" onto one shared
`IntelligenceStore` primitive; reused the Phase 2 relationship engine + timeline
and the Phase 3 graph service rather than rebuilding them; and kept the honesty
rule intact — the only computation AMBR performs is a transparent, clearly
labeled `source="derived"` weighted average over already-stored scores.

## Phase 7 — Enterprise Presentation Layer

> The frontend becomes the *visual operating system* of AMBR — closer to Linear /
> Superhuman / Datadog than a CRM. Pure presentation: all business logic stays on
> the server; every screen adapts to workspace, role, permissions, and realtime.

| Capability | Status |
|---|---|
| Permission-aware UI — sidebar, dashboard widgets, commands, and actions hide by role via `<Can>` + `usePermissions` (backend is the source of truth) | ✅ |
| Global realtime provider — ONE app-wide WebSocket, connection-status indicator, `useRealtimeEvent` subscriptions, no polling | ✅ |
| Command palette (⌘K) — fuzzy search over commands + navigation + entities, keyboard-driven, permission-filtered | ✅ |
| Unified fuzzy search (Part 13) — dependency-free subsequence matcher over a client index; semantic-search seam ready | ✅ |
| Notification Center — categorized, realtime badge; Activity feed on the shared connection | ✅ |
| Enterprise Dashboard — permission-aware widget grid (pipeline, executions, cost, health, signals, live activity) | ✅ |
| Consolidated design system — `Button/StatusBadge/Skeleton/EmptyState/MetricCard/ProgressBar` + one shared `SectionNav` replacing 4 duplicate navs (Part 25) | ✅ |
| Frontend SDK (`sdk.ui.notify/command/search/dialog/workspace`, `sdk.permissions`, `sdk.session`) via a global UI bus | ✅ |
| Header: breadcrumbs, ⌘K trigger, live connection indicator; grouped permission-filtered sidebar | ✅ |
| Frontend tests (Vitest + Testing Library): permission gating, nav filtering, fuzzy search, `<Can>` rendering | ✅ |

### Cross-phase design improvements (Phase 7)

Consolidated the four near-identical section-nav components into one `SectionNav`;
removed a duplicate per-page WebSocket by routing the AI activity feed through the
shared `RealtimeProvider`; and centralized cross-cutting UI actions behind a small
frontend SDK + UI bus so any component (or non-React code) can raise a toast or
open the palette without prop-drilling. Business logic remained entirely on the
server — the frontend only reflects backend-resolved permissions and data.

## Phase 8 — Enterprise Platform (production, scalability, security, observability)

> Transforms AMBR from a working platform into an enterprise-grade SaaS. Real,
> tested, production-*shaped* services over the same in-memory adapters behind the
> documented `AMBR_STORAGE_MODE` seam — binding real datastores is `bootstrap`
> wiring, not a redesign.

| Capability | Status |
|---|---|
| Observability — OpenTelemetry-shaped tracer (correlation/spans) + Prometheus-exportable metrics registry, wired via middleware (`X-Trace-ID` on every response, `/metrics`) | ✅ |
| Unified multi-level Cache (L1–L7) — TTL, versioned O(1) invalidation, tenant/workspace isolation, hit/miss metrics | ✅ |
| Secret Management — encrypted at rest (pluggable `Encryptor`, stdlib default), redacted metadata only to the frontend, audited reveals | ✅ |
| Billing — plans, per-tenant usage meters, limits, computed invoices (Stripe-ready) | ✅ |
| Data Protection (GDPR) — export, right-to-be-forgotten (audited), classification, retention policy | ✅ |
| Enterprise Search — permission-filtered hybrid (keyword + semantic) across CRM/knowledge/memory | ✅ |
| Background Jobs — registry + runner with real handlers (metrics/health/cache/reindex) | ✅ |
| Platform Health + Analytics aggregators; Module Registry (explicit boundaries + dependency graph) | ✅ |
| Admin Center API (`/api/v1/admin/*`) + infra probes (`/healthz`, `/metrics`) + admin frontend (health, observability, billing, secrets, modules) | ✅ |
| SDK (`sdk.platform.*` + `sdk.search`, `sdk.billing`) | ✅ |
| Deployment: Dockerfiles (non-root, healthchecks), Compose, K8s (Deployment/Service/HPA/probes), per-env config, CI (lint/test/build/scan) | ✅ |
| Tests: encryption round-trip + tamper detection, cache TTL/isolation/versioning, billing limits, permission-filtered search, data export/erase, health/jobs/modules | ✅ |

### Security fix found & fixed in Phase 8

The enterprise-search cache was keyed by query only, letting a lower-privileged
user in the same workspace receive a higher-privileged user's permission-filtered
hits. Fixed by folding a stable hash of the actor's permission set into the cache
key, with a regression test. This is the class of bug the isolation tests exist to
catch — and did. See [docs/07-security-assessment.md](docs/07-security-assessment.md).

---

## Repository layout

```
ambr/
├── backend/           # Python kernel (see backend/README.md)
│   ├── core/          # context, config, logging, errors, ids  (inmost layer)
│   ├── models/        # domain entities (+ tenant-scoped base)
│   ├── domain/        # Phase 2 shared: DomainEntity, state machine, relationships, quality
│   ├── context_engine/    # Phase 3: embeddings, vector store, semantic memory,
│   │                  #   knowledge search, graph, semantic search, context cache,
│   │                  #   context builder + AI request builder
│   ├── schemas/       # API-boundary Pydantic schemas
│   ├── repositories/  # storage abstraction (memory adapters + prepared adapters)
│   ├── services/      # business & platform services + 11 domain services (*_service/)
│   ├── ai_control_plane/  # Phase 4: agent/tool registries, gateway, execution,
│   │                  #   firewall, connectors, policy, approval, cost, resources,
│   │                  #   health, telemetry, learning, result, realtime
│   ├── execution_os/  # Phase 5: execution manager + handlers, queue, priority,
│   │                  #   dependency, scheduler, resource scheduler, retry,
│   │                  #   automation (rules/triggers/engine/templates), approvals,
│   │                  #   human tasks, notifications, history, snapshots, search, metrics
│   ├── sales_intelligence/  # Phase 6: versioned IntelligenceStore + cache, signals,
│   │                  #   scoring, profiles, buying committee, network discovery,
│   │                  #   predictions/recommendations, company/contact/market/competitive/
│   │                  #   footprint facets, unified intelligence, research orchestrator
│   ├── platform/     # Phase 8: observability (tracing/metrics), cache, secrets,
│   │                  #   billing, data protection, enterprise search, jobs,
│   │                  #   health/analytics aggregators, module registry (boundaries)
│   ├── events/        # event bus + broker adapters + event catalog
│   ├── security/      # permission catalog, RBAC, password hashing, tokens
│   ├── middleware/    # request pipeline (context, errors, rate limit)
│   ├── sdk/           # the internal SDK (kernel + domains + AI control plane)
│   ├── integrations/  # CrewAI + Temporal boundary clients
│   ├── api/           # FastAPI gateway (v1 routers incl. domains/ and ai/, + WS)
│   ├── workers/       # event consumers
│   ├── bootstrap.py   # composition root (wires everything)
│   └── tests/         # unit / service / security tests (64 tests)
└── frontend/          # Next.js + TypeScript + Tailwind — the visual OS (Phase 7)
    └── src/
        ├── app/       # routes: dashboard + Sales / Intelligence / AI Control /
        │              #   Execution OS / Memory / Knowledge / Analytics / Settings
        ├── components/# design system (ui.tsx), Sidebar/Header, SectionNav, Can,
        │              #   CommandPalette, Toaster, NotificationArea, section widgets
        ├── providers/ # RealtimeProvider (one app-wide WebSocket)
        ├── hooks/     # usePermissions
        └── lib/       # typed API services + mocks, auth context, permissions,
                       #   search (fuzzy), commands, frontend SDK (sdk.ui.*)
```

See [ARCHITECTURE.md](ARCHITECTURE.md) for the layered design and the rules that
keep it modular, isolated, and replaceable.

---

## Running it

### Backend

```bash
cd ambr
py -m pip install -r backend/requirements.txt   # or python -m pip ...
py -m pytest backend/tests -q                   # run the suite (30 tests)
py -m uvicorn backend.api.app:app --reload      # serve the gateway on :8000
```

The kernel itself (core/models/services/repositories/events/sdk) is **pure
standard library** — the dependencies are only for the HTTP gateway and tests.

Key endpoints (all under `/api/v1`):

- `POST /auth/provision` — bootstrap a tenant + owner (returns an access token)
- `POST /auth/login` — authenticate (tenant slug + email + password)
- `GET  /me` — current user, permissions, workspaces
- `GET/POST /users`, `PUT /users/{id}/roles`, `GET /roles`
- `GET/POST /workspaces`
- `GET/PUT /config`, `GET /features`, `PUT /features/override`
- `POST/GET/DELETE /sessions`
- `GET /audit`

Phase 2 domain endpoints (workspace-scoped): `/companies`, `/clients`,
`/contacts`, `/leads`, `/deals`, `/campaigns`, `/communications`, `/meetings`,
`/tasks`, `/knowledge`, `/timeline/{type}/{id}`, `/analytics/overview`.

Phase 3 context engine endpoints (under `/api/v1/context`, workspace-scoped):

- `POST /context/grounded` — assemble entity-grounded context
- `GET /context/search?q=` — unified semantic search (memory + knowledge)
- `POST /context/memory`, `GET /context/memory/recall?q=`, `DELETE /context/memory/{id}`
- `GET /context/knowledge/search?q=`, `GET /context/graph/{type}/{id}?depth=`

Phase 4 AI Control Plane endpoints (under `/api/v1/ai`, workspace-scoped):

- `GET/POST /ai/agents`, `GET/POST /ai/tools`, `POST /ai/tools/{id}/execute`
- `POST /ai/executions` — the single AI entry point; `GET /ai/executions[/{id}]`
- `POST /ai/executions/{id}/{cancel|pause|retry|approve|reject}`
- `GET /ai/approvals/pending`, `POST /ai/approvals/{id}/{grant|reject}`
- `GET /ai/cost`, `GET /ai/health`, `GET /ai/telemetry`, `GET /ai/resources`
- `WS /ai/realtime/ws?token=…&workspace_id=…` — realtime event stream (AI + execution OS)

Phase 5 Execution OS endpoints (under `/api/v1/operations`, workspace-scoped):

- `POST /operations/executions` — create any business execution; `GET [/{id}]`
- `POST /operations/executions/{id}/{pause|resume|cancel|retry|archive}`, `POST .../recover`
- `GET /operations/executions/{id}/{history|snapshots}`, `GET /operations/executions/search`
- `GET/POST /operations/automations`, `POST /operations/automations/from-template/{key}`, `.../{id}/run`
- `GET /operations/automations/templates`, `GET /operations/approvals/pending`, `.../{id}/{approve|reject|escalate}`
- `GET /operations/human-tasks/pending`, `GET /operations/notifications`, `GET/POST /operations/schedules`
- `GET /operations/queues`, `GET /operations/resources`, `GET /operations/metrics`

Phase 6 Sales Intelligence endpoints (under `/api/v1/intelligence`, workspace-scoped):

- `GET /intelligence/{subject_type}/{subject_id}` — unified intelligence ("give me the current context")
- `GET /intelligence/{st}/{sid}/{scores|profiles|predictions|recommendations|signals|buying-committee}`
- `PUT /intelligence/{st}/{sid}/{scores|profiles}`, `PUT .../buying-committee/members`
- `POST /intelligence/signals`, `GET /intelligence/signals/recent`
- `GET/PUT /intelligence/facets/{company|contact|competitive|digital_footprint}/{st}/{sid}`, `GET /intelligence/facets/market`
- `POST /intelligence/relationships/discover/{company_id}`, `GET /intelligence/relationships/graph/{type}/{id}`
- `POST /intelligence/research`, `GET /intelligence/research/context/{st}/{sid}`, `POST /intelligence/research/{id}/results`

Phase 8 Admin/Platform endpoints (under `/api/v1/admin`, plus unauthenticated infra probes):

- `GET /admin/health`, `GET /admin/metrics`, `GET /admin/metrics/prometheus`, `GET /admin/traces`, `GET /admin/analytics`
- `GET/PUT /admin/billing/subscription`, `GET /admin/billing/{usage|invoice}`
- `GET/PUT/DELETE /admin/secrets` (metadata only — plaintext never leaves the server)
- `GET /admin/search?q=`, `GET/POST /admin/jobs[/{name}/run]`, `GET /admin/modules[/graph]`
- `POST /admin/data-protection/{export|erase}`, `GET /admin/data-protection/retention`
- `GET /healthz` (liveness) · `GET /metrics` (Prometheus) — unauthenticated infra probes

Auth: send `Authorization: Bearer <token>`. Workspace-scoped endpoints also
require `X-Workspace-ID: <workspace_id>`.

### Frontend

```bash
cd frontend
npm install
cp .env.local.example .env.local     # NEXT_PUBLIC_AMBR_USE_MOCKS=true by default
npm run dev                          # http://localhost:3000
```

With mocks enabled the shell runs standalone. Set `NEXT_PUBLIC_AMBR_USE_MOCKS=false`
and point `AMBR_API_URL` at the backend to use the live gateway (requests are
proxied through Next's `/api` rewrite, so there is no CORS to configure).

---

## Design guarantees (enforced, not aspirational)

1. **No data mixing.** Every tenant-scoped read/write flows through a repository
   that filters by the active context's tenant (and workspace). There is no
   `get_all_leads()` without context. Cross-tenant access raises
   `TenantIsolationError`. Covered by `test_tenant_isolation.py`.
2. **Frontend never touches storage.** It calls typed API services only; those
   call the gateway; the gateway calls the SDK; the SDK calls services;
   services call repositories.
3. **Nothing hardcodes business rules.** Limits and toggles come from the
   Configuration + Feature Flag services, resolved per tenant/workspace.
4. **Temporary ≠ permanent memory.** A session's scratch context is discarded on
   close; promotion to durable memory is an explicit, audited call.
5. **Everything is replaceable.** Storage, event bus, and external clients sit
   behind interfaces; swapping them is a change in `bootstrap.py` only.
```
