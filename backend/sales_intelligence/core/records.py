"""Versioned intelligence record (Part 1).

An `IntelligenceRecord` holds one *facet* of intelligence about one entity — a
psychology profile, a win-probability prediction, a company profile, a score.
It is identified by `(subject_type, subject_id, intelligence_type)` and keeps a
full version history: every update appends a `RecordVersion` and never overwrites
the past (event-sourcing friendly). Confidence, source, freshness, and human
verification are first-class so downstream AI knows how much to trust each fact.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Optional

from backend.models.base import TenantScopedEntity


class VerificationStatus(str, Enum):
    UNVERIFIED = "unverified"
    AI_GENERATED = "ai_generated"
    HUMAN_VERIFIED = "human_verified"
    DISPUTED = "disputed"
    STALE = "stale"


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


@dataclass
class RecordVersion:
    version: int
    payload: dict[str, Any]
    confidence: float
    source: str
    actor: Optional[str]
    timestamp: datetime = field(default_factory=_utcnow)

    def to_dict(self) -> dict[str, Any]:
        return {
            "version": self.version, "payload": self.payload, "confidence": self.confidence,
            "source": self.source, "actor": self.actor, "timestamp": self.timestamp.isoformat(),
        }


@dataclass
class IntelligenceRecord(TenantScopedEntity):
    subject_type: str = ""              # "lead" | "company" | "contact" | "deal" | "workspace"
    subject_id: str = ""
    intelligence_type: str = ""         # "profile.psychology" | "prediction.win" | "company" | ...
    payload: dict[str, Any] = field(default_factory=dict)
    confidence: float = 0.0
    source: str = "manual"              # "ai" | "enrichment" | "manual" | "derived" | "import"
    verification: VerificationStatus = VerificationStatus.UNVERIFIED
    version: int = 1
    freshness: datetime = field(default_factory=_utcnow)
    history: list[RecordVersion] = field(default_factory=list)

    @property
    def key(self) -> str:
        return f"{self.subject_type}:{self.subject_id}:{self.intelligence_type}"

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "subject_type": self.subject_type,
            "subject_id": self.subject_id,
            "intelligence_type": self.intelligence_type,
            "payload": self.payload,
            "confidence": self.confidence,
            "source": self.source,
            "verification": self.verification.value,
            "version": self.version,
            "freshness": self.freshness.isoformat(),
            "created_by": self.created_by,
            "history_length": len(self.history),
        }
