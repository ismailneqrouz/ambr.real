"""Semantic Memory foundation service."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from backend.context_engine.embeddings.provider import EmbeddingProvider
from backend.context_engine.events import ContextEvents
from backend.context_engine.memory.models import MemoryKind, MemoryRecord
from backend.context_engine.memory.repository import InMemoryMemoryRepository
from backend.context_engine.vector.store import VectorHit, VectorRecord, VectorStore
from backend.core.context import RequestContext
from backend.core.ids import new_id
from backend.security.permissions import Permission
from backend.services.event_service import EventService
from backend.services.permission_service import PermissionService

_COLLECTION = "memory"


@dataclass
class RecalledMemory:
    record: MemoryRecord
    score: float


class MemoryFoundation:
    def __init__(
        self,
        *,
        repository: InMemoryMemoryRepository,
        vectors: VectorStore,
        embedder: EmbeddingProvider,
        permissions: PermissionService,
        events: EventService,
    ) -> None:
        self._repo = repository
        self._vectors = vectors
        self._embedder = embedder
        self._permissions = permissions
        self._events = events

    def _namespace(self, ctx: RequestContext) -> str:
        return f"{ctx.require_tenant()}:{ctx.require_workspace()}:{_COLLECTION}"

    # --- write ----------------------------------------------------------------

    def remember(
        self,
        ctx: RequestContext,
        *,
        content: str,
        kind: MemoryKind = MemoryKind.SEMANTIC,
        subject_type: Optional[str] = None,
        subject_id: Optional[str] = None,
        importance: float = 0.5,
        source: str = "manual",
    ) -> MemoryRecord:
        self._permissions.require(ctx, Permission.WRITE_MEMORY.value)
        record = MemoryRecord(
            id=new_id("mem"), kind=kind, content=content, subject_type=subject_type,
            subject_id=subject_id, importance=importance, source=source,
        )
        created = self._repo.create(record, ctx)
        # Embed and index the memory content for relevance recall.
        self._vectors.upsert(
            self._namespace(ctx),
            VectorRecord(
                id=created.id,
                vector=self._embedder.embed(content),
                metadata={
                    "kind": kind.value, "subject_type": subject_type or "",
                    "subject_id": subject_id or "", "importance": importance,
                },
            ),
        )
        self._events.publish(ctx, ContextEvents.MEMORY_REMEMBERED, {"memory_id": created.id})
        return created

    def forget(self, ctx: RequestContext, memory_id: str) -> None:
        self._permissions.require(ctx, Permission.WRITE_MEMORY.value)
        self._repo.remove(memory_id, ctx)
        self._vectors.delete(self._namespace(ctx), memory_id)
        self._events.publish(ctx, ContextEvents.MEMORY_FORGOTTEN, {"memory_id": memory_id})

    # --- read -----------------------------------------------------------------

    def recall(
        self,
        ctx: RequestContext,
        query: str,
        *,
        top_k: int = 5,
        subject_type: Optional[str] = None,
        subject_id: Optional[str] = None,
    ) -> list[RecalledMemory]:
        """Recall the most relevant memories for a query (optionally about a subject)."""
        self._permissions.require(ctx, Permission.ACCESS_MEMORY.value)
        where = {}
        if subject_type:
            where["subject_type"] = subject_type
        if subject_id:
            where["subject_id"] = subject_id
        hits: list[VectorHit] = self._vectors.query(
            self._namespace(ctx), self._embedder.embed(query), top_k=top_k, where=where or None
        )
        results: list[RecalledMemory] = []
        for hit in hits:
            record = self._repo.find_by_id(hit.id, ctx)
            if record:  # skip any vector whose record was removed
                results.append(RecalledMemory(record=record, score=hit.score))
        return results

    def for_subject(self, ctx: RequestContext, subject_type: str, subject_id: str) -> list[MemoryRecord]:
        self._permissions.require(ctx, Permission.ACCESS_MEMORY.value)
        return self._repo.list_for_subject(ctx, subject_type, subject_id)
