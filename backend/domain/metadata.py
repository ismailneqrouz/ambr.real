"""Entity metadata (Part 2).

Every domain object carries an `EntityMetadata` block describing *where the data
came from* and *how much to trust it* — not the business value itself. This is
the first thing the future AI layer inspects when deciding whether a fact is
usable, and it records whether a value was produced by a human or by an AI agent
(`created_by_ai`) so provenance is never ambiguous.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class EntityMetadata:
    source: str = "manual"          # "manual" | "import" | "enrichment" | "ai" | "system"
    created_by_ai: bool = False
    confidence: float = 1.0          # 0.0–1.0 overall confidence in this record
    tags: list[str] = field(default_factory=list)
    language: str = "en"
    # Free-form extension bag for domain-specific annotations.
    extra: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "source": self.source,
            "created_by_ai": self.created_by_ai,
            "confidence": self.confidence,
            "tags": list(self.tags),
            "language": self.language,
            "extra": dict(self.extra),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any] | None) -> "EntityMetadata":
        data = data or {}
        return cls(
            source=data.get("source", "manual"),
            created_by_ai=bool(data.get("created_by_ai", False)),
            confidence=float(data.get("confidence", 1.0)),
            tags=list(data.get("tags", [])),
            language=data.get("language", "en"),
            extra=dict(data.get("extra", {})),
        )
