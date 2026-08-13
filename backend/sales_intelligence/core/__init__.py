"""Shared intelligence primitives.

`IntelligenceStore` is the leverage point of Phase 6: one versioned, confidence-
scored, timeline-tracked container of intelligence about an entity. Most domain
engines are thin typed wrappers over it, which is how Phase 6 avoids duplicating
the same storage/versioning/confidence machinery a dozen times.
"""

from backend.sales_intelligence.core.records import (
    IntelligenceRecord,
    RecordVersion,
    VerificationStatus,
)
from backend.sales_intelligence.core.repository import InMemoryIntelligenceRepository
from backend.sales_intelligence.core.store import IntelligenceStore
from backend.sales_intelligence.core.cache import IntelligenceCache

__all__ = [
    "IntelligenceRecord",
    "RecordVersion",
    "VerificationStatus",
    "InMemoryIntelligenceRepository",
    "IntelligenceStore",
    "IntelligenceCache",
]
