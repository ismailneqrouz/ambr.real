"""Shared domain foundation.

Phase 2 turns AMBR into the single source of truth for business objects. Rather
than duplicate boilerplate across a dozen CRM domains, the common machinery lives
here and each domain service composes it:

* `base_entity`   — DomainEntity: the universal object shape (Part 2)
* `metadata`      — structured entity metadata (Part 2)
* `quality`       — data-quality value objects (Part 15)
* `state_machine` — reusable lifecycle engine (Part 13)
* `relationships` — relationship abstraction / graph seam (Part 14)
* `base_repository` — workspace-scoped domain repository
* `base_service`  — generic domain service (CRUD + lifecycle + events + timeline)

Every domain stays independent (its own models, schemas, rules, events,
permissions) while sharing these guarantees. Nothing here contains AI logic — it
is the structured world that the future Context Service and CrewAI agents read.
"""
