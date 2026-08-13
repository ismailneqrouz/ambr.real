"""Result Processor (Parts 11, 12).

CrewAI output is never trusted immediately. Every result runs this pipeline:

    Receive → Schema validation → Confidence validation → Policy validation →
    Business validation → (Memory / Knowledge / CRM / Timeline update) → Events

AMBR never lets a raw AI result modify the CRM directly. The processor produces a
`QualityAssessment` (confidence, completeness, validation status, human-review
flag) and only when the result is approved does it apply side effects through the
existing SDK domain services — and even then only structured, validated fields.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from backend.ai_control_plane.connectors.crewai_connector import CrewAIResult
from backend.ai_control_plane.execution.models import Execution, QualityAssessment
from backend.core.context import RequestContext
from backend.core.logging import get_logger
from backend.services.timeline_service.service import TimelineService

logger = get_logger("ambr.ai.result")

# Minimum confidence below which a result is flagged for human review.
_MIN_CONFIDENCE = 0.5


@dataclass
class ProcessedResult:
    quality: QualityAssessment
    output: dict[str, Any]
    applied_effects: list[str] = field(default_factory=list)


class ResultProcessor:
    def __init__(self, *, timeline: TimelineService) -> None:
        self._timeline = timeline

    def process(
        self,
        ctx: RequestContext,
        *,
        execution: Execution,
        result: CrewAIResult,
        expected_output: dict[str, Any],
        lead_score_sink=None,   # optional callable(ctx, lead_id, scores) -> None
        memory_sink=None,       # optional callable(ctx, key, value) -> None
    ) -> ProcessedResult:
        quality = QualityAssessment(source="crewai")
        reasons: list[str] = []

        if not result.ok:
            quality.rejected = True
            quality.validation_status = "rejected"
            quality.reasons = [result.error or "execution failed"]
            return ProcessedResult(quality=quality, output={})

        output = dict(result.output)

        # 1) Schema validation — every expected key must be present.
        missing = [k for k in expected_output if k not in output]
        if missing:
            reasons.append(f"missing expected keys: {missing}")
        quality.completeness = round(
            (len(expected_output) - len(missing)) / len(expected_output), 3
        ) if expected_output else 1.0

        # 2) Confidence validation — read confidence if the agent reported it.
        quality.confidence = float(output.get("confidence", 0.75))
        if quality.confidence < _MIN_CONFIDENCE:
            quality.human_review_required = True
            reasons.append("confidence below threshold")

        # 3) Policy/business validation — reject impossible values.
        for key in ("lead_score", "intent_score", "fit_score", "engagement_score"):
            if key in output and not (0.0 <= _as_float(output[key]) <= 1.0):
                reasons.append(f"{key} out of range")

        quality.reasons = reasons
        quality.rejected = bool(missing) or any("out of range" in r for r in reasons)
        quality.validation_status = "rejected" if quality.rejected else (
            "human_review" if quality.human_review_required else "approved"
        )

        applied: list[str] = []
        # 4) Apply side effects ONLY for approved results, via injected sinks.
        if quality.validation_status == "approved":
            if lead_score_sink and execution.lead_id and any(
                k in output for k in ("lead_score", "intent_score", "fit_score", "engagement_score")
            ):
                try:
                    lead_score_sink(ctx, execution.lead_id, output)
                    applied.append("crm.lead_scores")
                except Exception:  # noqa: BLE001 - never let a sink break processing
                    logger.exception("lead score sink failed")
            if memory_sink:
                try:
                    memory_sink(ctx, f"exec:{execution.id}", output)
                    applied.append("memory")
                except Exception:  # noqa: BLE001
                    logger.exception("memory sink failed")

        # Timeline entry for the execution's effect on its lead (if any).
        if execution.lead_id:
            self._timeline.record(
                ctx, entity_type="lead", entity_id=execution.lead_id,
                event_type="ai.result", metadata={"execution_id": execution.id, "status": quality.validation_status},
            )

        return ProcessedResult(quality=quality, output=output, applied_effects=applied)


def _as_float(v: Any) -> float:
    try:
        return float(v)
    except (TypeError, ValueError):
        return -1.0
