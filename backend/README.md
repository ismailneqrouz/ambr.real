# AMBR Backend Kernel

Clean, service-oriented Python architecture. The kernel is framework-agnostic;
FastAPI is only the transport at the edge.

## Layers

| Package | Responsibility | Depends on |
|---|---|---|
| `core` | RequestContext, config, logging, errors, ids | — |
| `models` | Domain entities + tenant-scoped base | core |
| `security` | Permission catalog, RBAC, password hashing, tokens | core, models |
| `repositories` | Storage abstraction: contracts + memory adapters + prepared adapters | core, models |
| `events` | Event bus, broker adapters, event-type catalog | core, models, repositories |
| `services` | Business & platform logic | core, models, repositories, events, security |
| `integrations` | CrewAI + Temporal boundary clients | core |
| `sdk` | Internal SDK (namespaces + aggregate) | services |
| `schemas` | API-boundary Pydantic models | — (edge only) |
| `middleware` | Request pipeline: context, errors, rate limit | core |
| `api` | FastAPI gateway: versioned routers, dependencies, app | sdk, schemas, middleware |
| `workers` | Event consumers | sdk, events |
| `bootstrap` | Composition root — wires adapters → services → SDK | everything |

## Composition root

`bootstrap.build_kernel(settings)` is the only place concrete adapters are
chosen. It returns a `Kernel` holding the `Settings`, the `AmbrSDK`, the
`ServiceRegistry`, and the shared store. The API app, workers, and tests all use
this.

Adapter selection is driven by `Settings`:

- `AMBR_STORAGE_MODE=memory|external`
- `AMBR_EVENT_BUS_MODE=memory|external`

`external` raises today (adapters are prepared, not implemented) — a deliberate
loud failure so you never silently run on an unfinished adapter.

## Testing

```bash
py -m pytest backend/tests -q
```

- `test_tenant_isolation.py` — no cross-tenant reads/writes; existence not leaked
- `test_workspace_isolation.py` — operational data scoped to workspace
- `test_permissions.py` — RBAC grants/denials + ABAC visibility narrowing
- `test_session_separation.py` — scratch discarded on close; explicit promotion
- `test_config_and_features.py` — hierarchy overrides + per-tenant isolation
- `test_execution_control_plane.py` — permission/feature/config gates before dispatch
- `test_events_and_audit.py` — event emission, tenant scoping, audit trail
- `test_api_gateway.py` — full HTTP flow (skips if FastAPI absent)

## Adding a new service

1. Write it in `services/`, taking repositories/other services by constructor
   injection. Never construct storage inside a service.
2. Wire it in `bootstrap.build_kernel` and add it to `ServiceRegistry`.
3. Expose it as an `sdk` namespace in `sdk/namespaces.py` + `sdk/sdk.py`.
4. Add a versioned router in `api/v1/` if it needs an HTTP surface.
5. Emit events for state changes; audit sensitive actions.
