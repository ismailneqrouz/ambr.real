"""Semantic Memory foundation.

Long-term memory: durable, embedded records recalled by relevance. This is
distinct from Phase 1's working key-value `MemoryService` (exact keys, scratch
promotion). Semantic memory answers "what do we know that's relevant to X?"

Records are tenant/workspace scoped; their embeddings live in the vector store
under a per-scope namespace, so recall never crosses a boundary. Reads require
`can_access_memory`; writes require `can_write_memory`.
"""

from backend.context_engine.memory.models import MemoryKind, MemoryRecord
from backend.context_engine.memory.repository import InMemoryMemoryRepository
from backend.context_engine.memory.service import MemoryFoundation, RecalledMemory

__all__ = [
    "MemoryRecord",
    "MemoryKind",
    "InMemoryMemoryRepository",
    "MemoryFoundation",
    "RecalledMemory",
]
