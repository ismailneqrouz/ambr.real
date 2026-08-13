"""Execution repository — searchable, tenant/workspace-scoped (Part 8)."""

from __future__ import annotations


from backend.ai_control_plane.execution.models import Execution, ExecutionStatus
from backend.core.context import RequestContext
from backend.repositories.base import TenantScopedRepository


class InMemoryExecutionRepository(TenantScopedRepository[Execution]):
    collection_name = "ai_executions"
    workspace_scoped = True

    def list_by_status(self, ctx: RequestContext, status: ExecutionStatus) -> list[Execution]:
        return self.list(ctx, predicate=lambda e: e.status == status)

    def list_for_lead(self, ctx: RequestContext, lead_id: str) -> list[Execution]:
        return self.list(ctx, predicate=lambda e: e.lead_id == lead_id)

    def list_active(self, ctx: RequestContext) -> list[Execution]:
        active = {
            ExecutionStatus.CREATED, ExecutionStatus.QUEUED, ExecutionStatus.VALIDATING,
            ExecutionStatus.WAITING, ExecutionStatus.RUNNING, ExecutionStatus.PAUSED,
            ExecutionStatus.RETRYING,
        }
        return self.list(ctx, predicate=lambda e: e.status in active)
