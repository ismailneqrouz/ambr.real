"""Intelligence record repository — tenant/workspace scoped."""

from __future__ import annotations

from typing import Optional

from backend.core.context import RequestContext
from backend.repositories.base import TenantScopedRepository
from backend.sales_intelligence.core.records import IntelligenceRecord


class InMemoryIntelligenceRepository(TenantScopedRepository[IntelligenceRecord]):
    collection_name = "intelligence_records"
    workspace_scoped = True

    def find_by_key(
        self, ctx: RequestContext, subject_type: str, subject_id: str, intelligence_type: str
    ) -> Optional[IntelligenceRecord]:
        return next(
            (
                r
                for r in self.list(ctx)
                if r.subject_type == subject_type
                and r.subject_id == subject_id
                and r.intelligence_type == intelligence_type
            ),
            None,
        )

    def list_for_subject(
        self, ctx: RequestContext, subject_type: str, subject_id: str
    ) -> list[IntelligenceRecord]:
        return self.list(
            ctx, predicate=lambda r: r.subject_type == subject_type and r.subject_id == subject_id
        )

    def list_by_type_prefix(self, ctx: RequestContext, prefix: str) -> list[IntelligenceRecord]:
        return self.list(ctx, predicate=lambda r: r.intelligence_type.startswith(prefix))
