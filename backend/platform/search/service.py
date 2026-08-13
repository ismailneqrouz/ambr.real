"""Enterprise search service.

Cross-domain search over CRM (companies/contacts/leads/deals), knowledge, and
memory — hybrid: a fast keyword scan plus the Phase 3 semantic search, merged and
ranked. Every hit is **permission-filtered**: a source is only searched if the
actor holds its view permission, so search can never surface data the role can't
see. Results are cached per query in the L5 semantic cache layer.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from typing import Any

from backend.core.context import RequestContext
from backend.platform.cache.service import CacheLayer, CacheService
from backend.security.permissions import Permission
from backend.services.permission_service import PermissionService


@dataclass
class SearchHit:
    kind: str          # "company" | "lead" | "contact" | "deal" | "knowledge" | "memory"
    id: str
    title: str
    subtitle: str
    score: float

    def to_dict(self) -> dict[str, Any]:
        return {"kind": self.kind, "id": self.id, "title": self.title, "subtitle": self.subtitle, "score": self.score}


def _kw_score(query: str, *fields: str) -> float:
    q = query.lower().strip()
    if not q:
        return 0.0
    text = " ".join(f for f in fields if f).lower()
    if q in text:
        return 1.0 - (text.index(q) / max(len(text), 1)) * 0.3
    # token overlap
    q_tokens = set(q.split())
    hits = sum(1 for t in q_tokens if t in text)
    return hits / len(q_tokens) * 0.6 if q_tokens else 0.0


class SearchService:
    def __init__(
        self,
        *,
        permissions: PermissionService,
        cache: CacheService,
        domains=None,          # DomainSDK
        context_engine=None,   # ContextEngineSDK (semantic search)
    ) -> None:
        self._permissions = permissions
        self._cache = cache
        self._domains = domains
        self._context_engine = context_engine

    def search(self, ctx: RequestContext, query: str, *, limit: int = 20) -> list[SearchHit]:
        # The cache key includes a fingerprint of the actor's permission set:
        # results are permission-filtered, so two users with different permissions
        # must not share a cache entry (even in the same workspace).
        perm_fp = hashlib.md5(",".join(sorted(ctx.permissions)).encode()).hexdigest()[:12]
        cache_key = f"search:{perm_fp}:{query}:{limit}"
        cached = self._cache.get(ctx, CacheLayer.SEMANTIC, cache_key)
        if cached is not None:
            return [SearchHit(**h) for h in cached]

        hits: list[SearchHit] = []
        can = lambda p: self._permissions.check(ctx, p)  # noqa: E731

        if self._domains is not None:
            if can(Permission.VIEW_COMPANIES.value):
                for c in self._domains.companies.list(ctx):
                    s = _kw_score(query, c.name, c.industry, c.domain)
                    if s > 0:
                        hits.append(SearchHit("company", c.id, c.name, f"{c.industry} · {c.location}", s))
            if can(Permission.VIEW_CONTACTS.value):
                for c in self._domains.contacts.list(ctx):
                    s = _kw_score(query, c.name, c.title, c.email)
                    if s > 0:
                        hits.append(SearchHit("contact", c.id, c.name, c.title, s))
            if can(Permission.VIEW_LEADS.value):
                for l in self._domains.leads.list(ctx):
                    s = _kw_score(query, l.id, l.source, l.status)
                    if s > 0:
                        hits.append(SearchHit("lead", l.id, l.id, f"{l.source} · {l.status}", s))
            if can(Permission.VIEW_DEALS.value):
                for d in self._domains.deals.list(ctx):
                    s = _kw_score(query, d.id, d.status, d.currency)
                    if s > 0:
                        hits.append(SearchHit("deal", d.id, d.id, f"{d.status} · {d.value}", s))

        # Semantic layer (memory + knowledge) — already permission-gated inside.
        if self._context_engine is not None:
            try:
                for r in self._context_engine.search.search(ctx, query, top_k=limit):
                    hits.append(SearchHit(r.source, r.id, r.title, r.snippet, float(r.score)))
            except Exception:  # noqa: BLE001 - a missing perm just yields no semantic hits
                pass

        hits.sort(key=lambda h: h.score, reverse=True)
        hits = hits[:limit]
        self._cache.set(ctx, CacheLayer.SEMANTIC, cache_key, [h.to_dict() for h in hits])
        return hits
