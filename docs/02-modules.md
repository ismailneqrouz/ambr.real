# 2. Modules & responsibilities

Every AMBR module, what it owns, and its future service boundary. This mirrors the
machine-readable manifest in `backend/platform/modules.py` (served at
`GET /api/v1/admin/modules`), which is the source of truth.

## Kernel & cross-cutting (Phase 1)

| Module | Responsibility | Boundary |
|---|---|---|
| `core` | RequestContext, config, structured logging, error taxonomy, ids | core |
| `events` | In-process event bus + Kafka/RabbitMQ/Redis-Streams adapters | core |
| `security` | Permission catalog (RBAC), password hashing, JWT tokens | identity |
| `middleware` | Request pipeline: context, errors, rate limit, observability | core |
| `repositories` | Storage abstraction: memory adapters + prepared external adapters | core |
| `identity` (`services/identity_service`) | Tenants, orgs, workspaces, users, teams, roles | identity |
| `configuration` | Hierarchical config (global→tenant→workspace→user) + feature flags | configuration |
| `audit` / `sessions` / `notifications` | Compliance trail; session isolation; base notifications | core/identity |

## CRM domain (Phase 2) — boundary `crm`

11 independent services on one `DomainService` base: `company`, `client`,
`contact`, `lead`, `deal`, `campaign`, `communication`, `meeting`, `task`,
`knowledge`, plus `timeline` (universal history) and `analytics` (read-only
aggregation). Shared foundation in `backend/domain/`: `DomainEntity`,
`StateMachine`, `RelationshipEngine`, data-quality value objects.

## Context & Memory (Phase 3) — boundary `context`

`context_engine`: embeddings (local lexical vectorizer), vector store abstraction,
semantic memory, knowledge search, graph query layer (over the CRM relationship
engine), unified semantic search, context cache, and the Context Builder + AI
Request Builder that ground an entity for an agent.

## AI Control Plane (Phase 4) — boundary `ai`

`ai_control_plane`: agent registry, tool registry, execution gateway (the single
entry point), Temporal + CrewAI connectors, execution registry + state machine,
AI Execution Package, Context Firewall, policy engine, approval engine, cost
service, resource manager, health monitor, telemetry, learning pipeline, result
processor, realtime hub.

## Execution OS (Phase 5) — boundary `execution`

`execution_os`: execution manager + handler registry ("everything is an
execution"), queues, priority/dependency engines, scheduler + resource scheduler,
retry manager, automation (rule/trigger/engine/templates), approval center, human
tasks, notification center, history + snapshots, recovery, search, metrics.

## Sales Intelligence (Phase 6) — boundary `intelligence`

`sales_intelligence`: one versioned `IntelligenceStore` + cache; signal engine;
scoring engine; profile/prediction/recommendation engines; buying committee;
network discovery; company/contact/market/competitive/footprint facets; unified
intelligence aggregator; research orchestrator.

## Enterprise Platform (Phase 8) — boundary `platform`

`platform`: observability (tracer + metrics registry), unified multi-level
`CacheService`, secret management (encrypted-at-rest), billing (plans/usage/
invoices), data protection (export/erase/retention), enterprise search
(permission-filtered hybrid), background job registry, platform health +
analytics aggregators, and the module/dependency registry.

## Frontend (Phase 7) — boundary `frontend`

`frontend/src`: app shell (permission-aware sidebar, header with breadcrumbs +
⌘K + realtime status), design system (`components/ui.tsx`), `RealtimeProvider`
(one WebSocket), command palette + fuzzy search, notification/activity centers,
per-domain typed API services, frontend SDK (`sdk.ui.*`), and the section pages
for every backend surface (40+ routes).

## Integrations — boundary `integrations`

`integrations`: CrewAI + Temporal boundary clients (Null/simulated today; real
transports swap in behind the same interface). The secret service + integration
platform are where Google/Slack/HubSpot/etc. adapters plug in.
