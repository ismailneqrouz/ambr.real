"""Scoring Engine.

A reusable score framework over the shared IntelligenceStore. Every score carries
raw value, confidence, calculation source, version, and timestamp. Scores are
usually *stored* (produced by external CrewAI agents, `source="ai"`), but the
engine also offers `compute_composite` — a transparent, deterministic weighted
average over already-stored component scores, labeled `source="derived"`. That is
honest math over stored inputs, not AI: AMBR never fabricates a score.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from backend.core.context import RequestContext
from backend.sales_intelligence.core.store import IntelligenceStore
from backend.sales_intelligence.events import IntelligenceEvents

# Canonical score names (Part 8).
SCORE_NAMES = [
    "lead", "company", "intent", "fit", "urgency", "budget", "relationship",
    "health", "momentum", "risk", "engagement", "champion", "buying_readiness",
    "win_probability",
]


@dataclass
class Score:
    name: str
    raw_value: float
    confidence: float
    source: str
    calculation_source: str
    version: int

    def to_dict(self) -> dict:
        return {
            "name": self.name, "raw_value": self.raw_value, "confidence": self.confidence,
            "source": self.source, "calculation_source": self.calculation_source, "version": self.version,
        }


class ScoringEngine:
    def __init__(self, *, store: IntelligenceStore) -> None:
        self._store = store

    def _type(self, name: str) -> str:
        return f"score.{name}"

    def put(
        self,
        ctx: RequestContext,
        *,
        subject_type: str,
        subject_id: str,
        name: str,
        raw_value: float,
        confidence: float = 0.8,
        source: str = "ai",
        calculation_source: str = "",
    ) -> Score:
        record = self._store.put(
            ctx, subject_type=subject_type, subject_id=subject_id, intelligence_type=self._type(name),
            payload={"raw_value": raw_value, "calculation_source": calculation_source},
            confidence=confidence, source=source, event_type=IntelligenceEvents.SCORE_UPDATED,
        )
        return self._to_score(name, record)

    def get(self, ctx: RequestContext, subject_type: str, subject_id: str, name: str) -> Optional[Score]:
        record = self._store.get(ctx, subject_type, subject_id, self._type(name))
        return self._to_score(name, record) if record else None

    def list_scores(self, ctx: RequestContext, subject_type: str, subject_id: str) -> list[Score]:
        records = self._store.list_for_subject(ctx, subject_type, subject_id)
        return [
            self._to_score(r.intelligence_type.split(".", 1)[1], r)
            for r in records if r.intelligence_type.startswith("score.")
        ]

    def compute_composite(
        self,
        ctx: RequestContext,
        *,
        subject_type: str,
        subject_id: str,
        name: str,
        components: dict[str, float],
    ) -> Score:
        """Deterministic weighted average of stored component scores → derived score."""
        total_weight = sum(components.values()) or 1.0
        acc = 0.0
        confidences: list[float] = []
        used: list[str] = []
        for comp_name, weight in components.items():
            comp = self.get(ctx, subject_type, subject_id, comp_name)
            if comp is None:
                continue
            acc += comp.raw_value * weight
            confidences.append(comp.confidence)
            used.append(comp_name)
        value = round(acc / total_weight, 4) if used else 0.0
        confidence = round(sum(confidences) / len(confidences), 3) if confidences else 0.0
        return self.put(
            ctx, subject_type=subject_type, subject_id=subject_id, name=name, raw_value=value,
            confidence=confidence, source="derived",
            calculation_source=f"weighted_avg({','.join(used)})",
        )

    @staticmethod
    def _to_score(name: str, record) -> Score:
        return Score(
            name=name, raw_value=float(record.payload.get("raw_value", 0.0)),
            confidence=record.confidence, source=record.source,
            calculation_source=record.payload.get("calculation_source", ""), version=record.version,
        )
