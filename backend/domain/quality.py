"""Data quality (Part 15).

Every *fact* — not just every record — can carry quality metadata so downstream
AI systems know how much to trust an individual value (e.g. an estimated company
revenue vs. a verified one). `QualifiedValue` wraps a value with its provenance
and trust signals; domains use it for fields where quality genuinely varies.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Generic, Optional, TypeVar

T = TypeVar("T")


class VerificationStatus(str, Enum):
    UNVERIFIED = "unverified"
    VERIFIED = "verified"
    DISPUTED = "disputed"
    STALE = "stale"


class ConflictStatus(str, Enum):
    NONE = "none"
    CONFLICTING_SOURCES = "conflicting_sources"
    RESOLVED = "resolved"


@dataclass
class QualityMetadata:
    confidence: float = 1.0                     # 0.0–1.0
    source: str = "manual"                      # manual | import | enrichment | ai | estimated
    freshness: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    verification: VerificationStatus = VerificationStatus.UNVERIFIED
    completeness: float = 1.0                   # 0.0–1.0 how complete the fact is
    conflict: ConflictStatus = ConflictStatus.NONE

    def to_dict(self) -> dict[str, Any]:
        return {
            "confidence": self.confidence,
            "source": self.source,
            "freshness": self.freshness.isoformat(),
            "verification": self.verification.value,
            "completeness": self.completeness,
            "conflict": self.conflict.value,
        }


@dataclass
class QualifiedValue(Generic[T]):
    """A value plus the quality signals attached to that specific value.

    Example — company revenue:
        QualifiedValue(value=50_000_000,
                       quality=QualityMetadata(confidence=0.65, source="estimated"))
    """

    value: Optional[T]
    quality: QualityMetadata = field(default_factory=QualityMetadata)

    def to_dict(self) -> dict[str, Any]:
        return {"value": self.value, "quality": self.quality.to_dict()}
