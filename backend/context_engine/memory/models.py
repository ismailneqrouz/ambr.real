"""Semantic memory record model."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Optional

from backend.models.base import TenantScopedEntity


class MemoryKind(str, Enum):
    EPISODIC = "episodic"     # something that happened ("call went well")
    SEMANTIC = "semantic"     # a durable fact ("prefers async demos")
    ENTITY = "entity"         # a fact about a specific entity (lead/company/...)


@dataclass
class MemoryRecord(TenantScopedEntity):
    kind: MemoryKind = MemoryKind.SEMANTIC
    content: str = ""                       # the natural-language memory
    subject_type: Optional[str] = None      # "lead" | "company" | ...
    subject_id: Optional[str] = None
    importance: float = 0.5                 # 0.0–1.0 (recall tie-breaker / decay input)
    source: str = "manual"                  # "manual" | "session" | "ai" | "import"
