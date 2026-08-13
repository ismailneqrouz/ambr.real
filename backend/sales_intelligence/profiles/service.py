"""Profile Engine.

Structured, versioned containers for the 13 profile types (psychology, pain,
budget, communication, ...). AMBR only stores/versions/serves them; CrewAI
populates the payloads. Each profile is just `intelligence_type = f"profile.{t}"`
in the shared store — no per-profile storage code.
"""

from __future__ import annotations

from typing import Any, Optional

from backend.core.context import RequestContext
from backend.core.errors import ValidationError
from backend.sales_intelligence.core.records import IntelligenceRecord
from backend.sales_intelligence.core.store import IntelligenceStore
from backend.sales_intelligence.events import IntelligenceEvents

PROFILE_TYPES = [
    "psychological", "pain_point", "budget", "communication", "risk", "decision_style",
    "buying_style", "motivation", "influence", "objection", "negotiation", "relationship", "trust",
]


class ProfileEngine:
    def __init__(self, *, store: IntelligenceStore) -> None:
        self._store = store

    def _type(self, profile_type: str) -> str:
        if profile_type not in PROFILE_TYPES:
            raise ValidationError(
                f"unknown profile type '{profile_type}'", details={"allowed": PROFILE_TYPES}
            )
        return f"profile.{profile_type}"

    def put(
        self,
        ctx: RequestContext,
        *,
        subject_type: str,
        subject_id: str,
        profile_type: str,
        data: dict[str, Any],
        confidence: float = 0.75,
        source: str = "ai",
        merge: bool = True,
    ) -> IntelligenceRecord:
        return self._store.put(
            ctx, subject_type=subject_type, subject_id=subject_id,
            intelligence_type=self._type(profile_type), payload=data,
            confidence=confidence, source=source, merge=merge,
            event_type=IntelligenceEvents.PROFILE_UPDATED,
        )

    def get(
        self, ctx: RequestContext, subject_type: str, subject_id: str, profile_type: str
    ) -> Optional[IntelligenceRecord]:
        return self._store.get(ctx, subject_type, subject_id, self._type(profile_type))

    def all_profiles(
        self, ctx: RequestContext, subject_type: str, subject_id: str
    ) -> dict[str, dict[str, Any]]:
        records = self._store.list_for_subject(ctx, subject_type, subject_id)
        return {
            r.intelligence_type.split(".", 1)[1]: r.payload
            for r in records if r.intelligence_type.startswith("profile.")
        }
