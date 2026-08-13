# 7. Security assessment

Posture: **strong isolation and authorization by construction; sound secret
handling; the remaining gaps are operational (real crypto backend, real datastore
encryption) rather than design flaws.** One real bug was found and fixed during
Phase 8 (below).

## Strengths (enforced structurally, not by convention)

- **Multi-tenant isolation is a type-system property.** Every tenant-owned entity
  extends `TenantScopedEntity`; `TenantScopedRepository` stamps scope on write and
  filters on read, returning "not found" across tenants (no existence leak). This
  is verified by isolation tests in every phase (tenant + workspace).
- **Authorization is centralized and granular.** ~60 permission keys; every
  sensitive action calls `permissions.require(...)`. The API re-checks on every
  request, so frontend permission-hiding is UX, never a security boundary.
- **The RequestContext can't be forged client-side.** Identity is rebuilt from a
  signed token per request; permissions are resolved *fresh* (a revoked grant
  takes effect immediately — not cached in the token).
- **Context Firewall.** Context leaving AMBR for an external agent is reduced to
  the keys the agent declared it needs, with PII redaction — least privilege at
  the AI boundary.
- **Secrets never reach the frontend.** The secrets API returns only redacted
  metadata (provider, scope, last-4). Plaintext is decryptable solely by
  server-side callers under `can_manage_secrets`, and every reveal is audited.
- **Everything sensitive is audited** with who/what/when/where/old→new/reason.
- **Rate limiting** at the gateway; **input validation** via Pydantic at the edge;
  centralized error translation prevents stack-trace leaks.

## Finding fixed in Phase 8 (real)

**Search cache permission bleak (fixed).** The enterprise search cache was keyed
by `(query)` only, so within one workspace a lower-privileged user could receive a
higher-privileged user's cached (permission-filtered) hits. Fix: the cache key now
includes a stable hash of the actor's permission set
(`platform/search/service.py`), and a regression test asserts a stripped-
permission context gets no forbidden hits. This is exactly the class of bug the
test suite is meant to catch — and did.

## Gaps before launch (operational, not architectural)

| Area | Current | Required for production |
|---|---|---|
| Secret encryption backend | `HmacStreamEncryptor` (real, stdlib) | AES-GCM / cloud KMS via the `Encryptor` interface |
| Encryption at rest (data) | n/a (in-memory) | DB/disk encryption when Postgres/object storage are bound |
| Encryption in transit | n/a locally | TLS termination at ingress; mTLS between services if split |
| Token rotation | tokens expire; no rotation scheduler | JWKS rotation + refresh tokens (schedule via job registry) |
| Secret backup | in the store | encrypted secret backup + restore (see readiness) |
| Dependency/SAST scanning | CI includes `pip-audit` / `npm audit` hooks | wire SAST (e.g. CodeQL/Bandit) into CI gates |
| WAF / DDoS | none | at the edge (cloud provider) |

## ABAC readiness

RBAC is live; the ABAC seam exists (`PermissionService._evaluate_abac` already
narrows by resource visibility — e.g. PRIVATE resources restrict to the creator).
Attribute rules (team ownership, per-object overrides) attach there without
changing call sites.

## Compliance foundation (GDPR)

Data protection service provides export (right to access), erasure (right to be
forgotten, audited), data classification levels, and configurable retention. The
field-level crypto-shredding of historical copies binds to the storage adapters.

## Verdict

The parts that are hard to retrofit — tenant isolation, authorization, context
firewalling, audit, secret non-exposure — are **done and enforced by
construction**. The remaining items are standard production hardening (real crypto
backend, TLS, scanning, rotation) that slot into existing seams.
