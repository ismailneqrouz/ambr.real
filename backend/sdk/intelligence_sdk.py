"""Sales Intelligence SDK (Part 20).

Extends AMBR's internal language with the intelligence backbone, grouped under
`sdk.intel`, with the most-used namespaces aliased at the SDK top level
(`sdk.intelligence`, `sdk.signals`, `sdk.relationships`, `sdk.buying_committee`,
`sdk.predictions`, `sdk.recommendations`, `sdk.profiles`, `sdk.market`,
`sdk.company`, `sdk.research`). Every method takes an explicit RequestContext.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from backend.core.context import RequestContext
from backend.sales_intelligence.sales_intelligence import SalesIntelligence


class IntelligenceNamespace:
    def __init__(self, si: SalesIntelligence) -> None:
        self._si = si

    def get(self, ctx: RequestContext, subject_type: str, subject_id: str, *, use_cache: bool = True):
        """Unified intelligence for an entity — 'give me the current context'."""
        return self._si.unified.get(ctx, subject_type, subject_id, use_cache=use_cache)

    def update(self, ctx: RequestContext, *, subject_type: str, subject_id: str, intelligence_type: str, payload: dict, **kwargs: Any):
        return self._si.store.put(ctx, subject_type=subject_type, subject_id=subject_id, intelligence_type=intelligence_type, payload=payload, **kwargs)

    def record(self, ctx: RequestContext, subject_type: str, subject_id: str, intelligence_type: str):
        return self._si.store.get(ctx, subject_type, subject_id, intelligence_type)

    def list_records(self, ctx: RequestContext, subject_type: str, subject_id: str):
        return self._si.store.list_for_subject(ctx, subject_type, subject_id)

    def history(self, ctx: RequestContext, subject_type: str, subject_id: str, intelligence_type: str):
        return self._si.store.history(ctx, subject_type, subject_id, intelligence_type)


class SignalsNamespace:
    def __init__(self, si: SalesIntelligence) -> None:
        self._si = si

    def collect(self, ctx: RequestContext, **kwargs: Any):
        return self._si.signals.collect(ctx, **kwargs)

    def for_subject(self, ctx: RequestContext, subject_type: str, subject_id: str):
        return self._si.signals.list_for_subject(ctx, subject_type, subject_id)

    def recent(self, ctx: RequestContext, *, limit: int = 100):
        return self._si.signals.recent(ctx, limit=limit)


class RelationshipsNamespace:
    def __init__(self, si: SalesIntelligence) -> None:
        self._si = si

    def discover(self, ctx: RequestContext, company_id: str):
        return self._si.network.discover(ctx, company_id)

    def create(self, ctx: RequestContext, **kwargs: Any):
        return self._si.network.record_connection(ctx, **kwargs)

    def search(self, ctx: RequestContext, entity_type: str, entity_id: str, *, depth: int = 2):
        if self._si.network._graph is None:  # noqa: SLF001
            return {"nodes": [], "edges": []}
        return self._si.network._graph.subgraph(ctx, entity_type, entity_id, depth=depth).to_dict()  # noqa: SLF001


class BuyingCommitteeNamespace:
    def __init__(self, si: SalesIntelligence) -> None:
        self._si = si

    def get(self, ctx: RequestContext, subject_type: str, subject_id: str):
        return self._si.buying_committee.get(ctx, subject_type, subject_id)

    def upsert_member(self, ctx: RequestContext, **kwargs: Any):
        return self._si.buying_committee.upsert_member(ctx, **kwargs)

    def set_decision_flow(self, ctx: RequestContext, subject_type: str, subject_id: str, flow: list):
        return self._si.buying_committee.set_decision_flow(ctx, subject_type, subject_id, flow)


class PredictionsNamespace:
    def __init__(self, si: SalesIntelligence) -> None:
        self._si = si

    def store(self, ctx: RequestContext, **kwargs: Any):
        return self._si.predictions.store_prediction(ctx, **kwargs)

    def get(self, ctx: RequestContext, subject_type: str, subject_id: str, prediction_type: str):
        return self._si.predictions.get(ctx, subject_type, subject_id, prediction_type)

    def all(self, ctx: RequestContext, subject_type: str, subject_id: str):
        return self._si.predictions.all_predictions(ctx, subject_type, subject_id)


class RecommendationsNamespace:
    def __init__(self, si: SalesIntelligence) -> None:
        self._si = si

    def store(self, ctx: RequestContext, **kwargs: Any):
        return self._si.recommendations.store_recommendation(ctx, **kwargs)

    def get(self, ctx: RequestContext, subject_type: str, subject_id: str):
        return self._si.recommendations.all_recommendations(ctx, subject_type, subject_id)


class ProfilesNamespace:
    def __init__(self, si: SalesIntelligence) -> None:
        self._si = si

    def put(self, ctx: RequestContext, **kwargs: Any):
        return self._si.profiles.put(ctx, **kwargs)

    def get(self, ctx: RequestContext, subject_type: str, subject_id: str, profile_type: str):
        return self._si.profiles.get(ctx, subject_type, subject_id, profile_type)

    def all(self, ctx: RequestContext, subject_type: str, subject_id: str):
        return self._si.profiles.all_profiles(ctx, subject_type, subject_id)


class ScoresNamespace:
    def __init__(self, si: SalesIntelligence) -> None:
        self._si = si

    def put(self, ctx: RequestContext, **kwargs: Any):
        return self._si.scoring.put(ctx, **kwargs)

    def get(self, ctx: RequestContext, subject_type: str, subject_id: str, name: str):
        return self._si.scoring.get(ctx, subject_type, subject_id, name)

    def list(self, ctx: RequestContext, subject_type: str, subject_id: str):
        return self._si.scoring.list_scores(ctx, subject_type, subject_id)

    def composite(self, ctx: RequestContext, **kwargs: Any):
        return self._si.scoring.compute_composite(ctx, **kwargs)


class _FacetNamespace:
    def __init__(self, engine) -> None:
        self._engine = engine

    def put(self, ctx: RequestContext, **kwargs: Any):
        return self._engine.put(ctx, **kwargs)

    def get(self, ctx: RequestContext, subject_type: str, subject_id: str):
        return self._engine.get(ctx, subject_type, subject_id)


class ResearchNamespace:
    def __init__(self, si: SalesIntelligence) -> None:
        self._si = si

    def request(self, ctx: RequestContext, **kwargs: Any):
        return self._si.research.request(ctx, **kwargs)

    def get_context(self, ctx: RequestContext, subject_type: str, subject_id: str):
        return self._si.research.get_context(ctx, subject_type, subject_id)

    def submit_results(self, ctx: RequestContext, request_id: str, updates: dict):
        return self._si.research.submit_results(ctx, request_id, updates)

    def list(self, ctx: RequestContext):
        return self._si.research.list(ctx)


@dataclass
class IntelligenceSDK:
    intelligence: IntelligenceNamespace
    signals: SignalsNamespace
    relationships: RelationshipsNamespace
    buying_committee: BuyingCommitteeNamespace
    predictions: PredictionsNamespace
    recommendations: RecommendationsNamespace
    profiles: ProfilesNamespace
    scores: ScoresNamespace
    company: _FacetNamespace
    contact: _FacetNamespace
    market: _FacetNamespace
    competitive: _FacetNamespace
    footprint: _FacetNamespace
    research: ResearchNamespace


def build_intelligence_sdk(si: SalesIntelligence) -> IntelligenceSDK:
    return IntelligenceSDK(
        intelligence=IntelligenceNamespace(si),
        signals=SignalsNamespace(si),
        relationships=RelationshipsNamespace(si),
        buying_committee=BuyingCommitteeNamespace(si),
        predictions=PredictionsNamespace(si),
        recommendations=RecommendationsNamespace(si),
        profiles=ProfilesNamespace(si),
        scores=ScoresNamespace(si),
        company=_FacetNamespace(si.company),
        contact=_FacetNamespace(si.contact),
        market=_FacetNamespace(si.market),
        competitive=_FacetNamespace(si.competitive),
        footprint=_FacetNamespace(si.footprint),
        research=ResearchNamespace(si),
    )
