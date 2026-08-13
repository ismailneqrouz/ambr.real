"""Unified Sales Intelligence service.

Assembles every facet of intelligence about one entity into a single object —
signals, profiles, scores, predictions, recommendations, buying committee,
company/contact/market/competitive/footprint intelligence, relationship
neighbors, plus freshness/confidence/research-status roll-ups. This is what an
external agent asks for ("give me the current context"). Cached (version-aware,
event-invalidated) so hundreds of agents can read cheaply.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from backend.core.context import RequestContext
from backend.sales_intelligence.buying_committee.service import BuyingCommitteeEngine
from backend.sales_intelligence.core.cache import IntelligenceCache
from backend.sales_intelligence.core.store import IntelligenceStore
from backend.sales_intelligence.signals.service import SignalEngine
from backend.security.permissions import Permission
from backend.services.permission_service import PermissionService

# Bucket an intelligence_type into a section of the unified object.
_SINGLE_FACETS = {"company", "contact", "market", "competitive", "digital_footprint", "buying_committee"}


class UnifiedIntelligenceService:
    def __init__(
        self,
        *,
        store: IntelligenceStore,
        signals: SignalEngine,
        buying_committee: BuyingCommitteeEngine,
        cache: IntelligenceCache,
        permissions: PermissionService,
        graph=None,
    ) -> None:
        self._store = store
        self._signals = signals
        self._committee = buying_committee
        self._cache = cache
        self._permissions = permissions
        self._graph = graph

    def get(
        self, ctx: RequestContext, subject_type: str, subject_id: str, *, use_cache: bool = True
    ) -> dict[str, Any]:
        self._permissions.require(ctx, Permission.VIEW_INTELLIGENCE.value)
        tenant, workspace = ctx.require_tenant(), ctx.require_workspace()
        if use_cache:
            cached = self._cache.get(tenant, workspace, subject_type, subject_id)
            if cached is not None:
                return cached

        records = self._store.list_for_subject(ctx, subject_type, subject_id)
        profiles: dict[str, Any] = {}
        scores: dict[str, Any] = {}
        predictions: dict[str, Any] = {}
        recommendations: dict[str, Any] = {}
        facets: dict[str, Any] = {}
        confidences: list[float] = []
        freshest: datetime | None = None

        for r in records:
            confidences.append(r.confidence)
            freshest = r.freshness if freshest is None else max(freshest, r.freshness)
            t = r.intelligence_type
            if t.startswith("profile."):
                profiles[t.split(".", 1)[1]] = {"payload": r.payload, "confidence": r.confidence, "version": r.version}
            elif t.startswith("score."):
                scores[t.split(".", 1)[1]] = {"value": r.payload.get("raw_value"), "confidence": r.confidence}
            elif t.startswith("prediction."):
                predictions[t.split(".", 1)[1]] = {**r.payload, "confidence": r.confidence}
            elif t.startswith("recommendation."):
                recommendations[t.split(".", 1)[1]] = {**r.payload, "confidence": r.confidence}
            elif t in _SINGLE_FACETS:
                facets[t] = {"payload": r.payload, "confidence": r.confidence, "version": r.version}

        neighbors = []
        if self._graph is not None:
            try:
                neighbors = self._graph.subgraph(ctx, subject_type, subject_id, depth=1).nodes
            except Exception:  # noqa: BLE001
                neighbors = []

        overall_confidence = round(sum(confidences) / len(confidences), 3) if confidences else 0.0
        bundle = {
            "subject_type": subject_type,
            "subject_id": subject_id,
            "signals": [s.to_dict() for s in self._signals.list_for_subject(ctx, subject_type, subject_id, limit=25)],
            "profiles": profiles,
            "scores": scores,
            "predictions": predictions,
            "recommendations": recommendations,
            "company_intelligence": facets.get("company"),
            "contact_intelligence": facets.get("contact"),
            "competitive_intelligence": facets.get("competitive"),
            "digital_footprint": facets.get("digital_footprint"),
            "buying_committee": self._committee.get(ctx, subject_type, subject_id),
            "relationships": neighbors,
            "confidence": overall_confidence,
            "freshness": freshest.isoformat() if freshest else None,
            "facet_count": len(records),
            "research_status": "fresh" if records else "empty",
        }
        if use_cache:
            self._cache.set(tenant, workspace, subject_type, subject_id, bundle)
        return bundle
