# AMBR — Engineering deliverables (Phase 8)

The Phase 8 review artifacts, produced as the platform reached enterprise
readiness. These are honest, code-referenced assessments — not marketing.

1. [Architecture review](01-architecture-review.md) — the whole codebase, layer by layer.
2. [Modules & responsibilities](02-modules.md) — every module, what it owns.
3. [Dependency graph](03-dependency-graph.md) — how the major services relate.
4. [Future improvements](04-future-improvements.md) — next phases (no AI agents).
5. [Technical debt report](05-technical-debt.md) — what's owed, prioritized.
6. [Scalability assessment](06-scalability-assessment.md) — 10 → 10,000 customers.
7. [Security assessment](07-security-assessment.md) — posture, findings, gaps.
8. [Production readiness checklist](08-production-readiness.md) — go/no-go per item.
9. [Final architecture audit](09-final-architecture-audit.md) — Principal-Engineer verification pass: 25-section report, scores, and the fixes applied (secret isolation, GDPR erasure authority, dead-code removal).

See also: [ARCHITECTURE.md](../ARCHITECTURE.md) (layered design), [README.md](../README.md)
(phase-by-phase capability map), [DEPLOYMENT.md](DEPLOYMENT.md) (running it).

## The one framing that governs all eight documents

AMBR is an **in-memory reference implementation with production-shaped
architecture**. Every service is real, tested, isolated, and event-driven — but
persistence runs on in-memory adapters behind the documented `AMBR_STORAGE_MODE`
seam. "Production ready" in these documents means *the architecture is ready*;
the remaining launch work is binding the external datastore adapters (Postgres,
Neo4j, Redis, a vector DB, object storage) that are already interfaced. That is
wiring in `bootstrap.py`, not a redesign — which is exactly the property Phase 8
was asked to prove.
