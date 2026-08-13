"""Semantic memory repository — tenant/workspace scoped."""

from __future__ import annotations

from backend.context_engine.memory.models import MemoryRecord
from backend.core.context import RequestContext
from backend.repositories.base import TenantScopedRepository


class InMemoryMemoryRepository(TenantScopedRepository[MemoryRecord]):
    collection_name = "semantic_memory"
    workspace_scoped = True

    def list_for_subject(
        self, ctx: RequestContext, subject_type: str, subject_id: str
    ) -> list[MemoryRecord]:
        return self.list(
            ctx, predicate=lambda m: m.subject_type == subject_type and m.subject_id == subject_id
        )
