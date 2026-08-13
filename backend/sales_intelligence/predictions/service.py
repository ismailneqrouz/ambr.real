"""Prediction + Recommendation engines (Parts 12, 13).

Infrastructure only. AMBR stores versioned predictions (value, confidence,
explanation, outcome) and recommendations (structured next-best-actions) that
external agents generate. No prediction is computed here — outcome tracking lets
the Phase 4 learning pipeline later compare prediction to reality.
"""

from __future__ import annotations

from typing import Any, Optional

from backend.core.context import RequestContext
from backend.sales_intelligence.core.records import IntelligenceRecord
from backend.sales_intelligence.core.store import IntelligenceStore
from backend.sales_intelligence.events import IntelligenceEvents

PREDICTION_TYPES = [
    "deal_success", "lead_conversion", "meeting_probability", "reply_probability",
    "proposal_acceptance", "renewal_risk", "churn_risk", "upsell", "expansion",
]

RECOMMENDATION_TYPES = [
    "next_action", "channel", "meeting_timing", "stakeholders", "campaign", "content", "sequence",
]


class PredictionEngine:
    def __init__(self, *, store: IntelligenceStore) -> None:
        self._store = store

    def store_prediction(
        self,
        ctx: RequestContext,
        *,
        subject_type: str,
        subject_id: str,
        prediction_type: str,
        value: float,
        confidence: float = 0.7,
        explanation: str = "",
        source: str = "ai",
    ) -> IntelligenceRecord:
        return self._store.put(
            ctx, subject_type=subject_type, subject_id=subject_id,
            intelligence_type=f"prediction.{prediction_type}",
            payload={"value": value, "explanation": explanation, "outcome": None},
            confidence=confidence, source=source,
            event_type=IntelligenceEvents.PREDICTION_GENERATED,
        )

    def record_outcome(
        self, ctx: RequestContext, *, subject_type: str, subject_id: str,
        prediction_type: str, outcome: Any,
    ) -> Optional[IntelligenceRecord]:
        existing = self._store.get(ctx, subject_type, subject_id, f"prediction.{prediction_type}")
        if not existing:
            return None
        payload = {**existing.payload, "outcome": outcome}
        return self._store.put(
            ctx, subject_type=subject_type, subject_id=subject_id,
            intelligence_type=f"prediction.{prediction_type}", payload=payload,
            confidence=existing.confidence, source="human",
        )

    def get(self, ctx, subject_type, subject_id, prediction_type) -> Optional[IntelligenceRecord]:
        return self._store.get(ctx, subject_type, subject_id, f"prediction.{prediction_type}")

    def all_predictions(self, ctx, subject_type, subject_id) -> dict[str, Any]:
        records = self._store.list_for_subject(ctx, subject_type, subject_id)
        return {
            r.intelligence_type.split(".", 1)[1]: r.payload
            for r in records if r.intelligence_type.startswith("prediction.")
        }


class RecommendationEngine:
    def __init__(self, *, store: IntelligenceStore) -> None:
        self._store = store

    def store_recommendation(
        self,
        ctx: RequestContext,
        *,
        subject_type: str,
        subject_id: str,
        recommendation_type: str,
        recommendation: dict[str, Any],
        confidence: float = 0.7,
        source: str = "ai",
    ) -> IntelligenceRecord:
        return self._store.put(
            ctx, subject_type=subject_type, subject_id=subject_id,
            intelligence_type=f"recommendation.{recommendation_type}",
            payload={**recommendation, "accepted": None},
            confidence=confidence, source=source,
            event_type=IntelligenceEvents.RECOMMENDATION_UPDATED,
        )

    def accept(self, ctx, subject_type, subject_id, recommendation_type) -> Optional[IntelligenceRecord]:
        existing = self._store.get(ctx, subject_type, subject_id, f"recommendation.{recommendation_type}")
        if not existing:
            return None
        return self._store.put(
            ctx, subject_type=subject_type, subject_id=subject_id,
            intelligence_type=f"recommendation.{recommendation_type}",
            payload={**existing.payload, "accepted": True}, confidence=existing.confidence, source="human",
        )

    def all_recommendations(self, ctx, subject_type, subject_id) -> dict[str, Any]:
        records = self._store.list_for_subject(ctx, subject_type, subject_id)
        return {
            r.intelligence_type.split(".", 1)[1]: r.payload
            for r in records if r.intelligence_type.startswith("recommendation.")
        }
