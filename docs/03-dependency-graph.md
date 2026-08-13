# 3. Dependency graph

Generated from the module manifests (`backend/platform/modules.py`, served at
`GET /api/v1/admin/modules/graph`). Edges point from a module to what it depends
on. There are **no cycles** — a property enforced by the inward-pointing layering.

## Major-service graph

```
                         ┌─────────┐
                         │  core   │  (context, config, logging, errors, ids, events)
                         └────▲────┘
                              │ (everything depends on core + events)
             ┌────────────────┼─────────────────┐
             │                │                  │
        ┌────┴─────┐    ┌─────┴──────┐    ┌──────┴───────┐
        │ security │    │  identity  │    │ configuration│
        └────▲─────┘    └─────▲──────┘    └──────▲───────┘
             └──────────┬─────┘                  │
                        │                         │
                   ┌────┴────┐                    │
                   │   crm   │◄───────────────────┘
                   └────▲────┘
                        │
                   ┌────┴────┐
                   │ context │ (builder, firewall, memory, knowledge, graph)
                   └────▲────┘
                        │
              ┌─────────┴──────────┐
              │  ai_control_plane  │ (gateway, connectors, policy, cost, health)
              └─────────▲──────────┘
                        │
              ┌─────────┴──────────┐
              │    execution_os    │ (manager, queues, automation, approvals)
              └─────────▲──────────┘
                        │
              ┌─────────┴──────────┐
              │ sales_intelligence │ (signals, scores, committee, research)
              └────────────────────┘

   ┌──────────┐    observes/administers everything beneath it
   │ platform │────────────────────────────────────────────────► (all boundaries)
   └──────────┘   (observability, cache, secrets, billing, search, jobs, admin)
```

## Adjacency (module → depends_on)

| Module | Depends on |
|---|---|
| identity | core, security, events |
| configuration | core, events |
| crm | core, identity, events |
| context | core, crm, events |
| ai_control_plane | core, context, configuration, events |
| execution_os | core, ai_control_plane, crm, events |
| sales_intelligence | core, crm, context, execution_os, events |
| notifications | core, identity, events |
| analytics | crm, execution_os, ai_control_plane |
| platform | core, identity, events |
| integrations | core, platform |

## Event coupling (the loose kind)

Beyond direct calls, modules are coupled through the **event bus** — the coupling
you *want*, because it's replaceable with a broker:

- `crm` publishes `lead.*`, `deal.*`, `company.*`, `campaign.*`.
- `execution_os` **consumes** `lead.created`/`deal.won`/`meeting.completed` (via
  the trigger engine) and publishes `execution.*`, `automation.*`, `approval.*`.
- `context` cache **consumes** domain change events to invalidate.
- `sales_intelligence` cache **consumes** `intel.*`; the realtime hub **consumes**
  `ai.*` + `execution.*` to push to the frontend.

This is why splitting a module into a service is tractable: its inbound coupling
is a named dependency list, its outbound coupling is an event prefix.

## Extraction order (if microservices are ever needed)

Leaf-first, by fan-in: `sales_intelligence` → `execution_os` → `ai_control_plane`
→ `context` → `crm`, with `identity`/`configuration`/`platform`/`events` becoming
shared platform services. Each extraction is: lift the module + its manifest +
its API prefix + its event topics; replace in-process SDK calls with HTTP/gRPC to
the named dependencies. No business logic changes.
