"""Business execution repository.

Tenant/workspace-scoped storage with the query helpers the search + metrics
subsystems need, plus **optimistic-locking** saves: `save_versioned` refuses to
persist an execution whose stored version has moved on since it was read, so
concurrent lifecycle transitions can't silently clobber each other.
"""

from __future__ import annotations

import copy
from typing import Optional

from backend.core.context import RequestContext
from backend.core.errors import ConflictError, NotFoundError
from backend.execution_os.models import BusinessExecution, ExecutionStatus
from backend.repositories.base import TenantScopedRepository


class InMemoryExecutionOSRepository(TenantScopedRepository[BusinessExecution]):
    collection_name = "business_executions"
    workspace_scoped = True

    def save_versioned(self, execution: BusinessExecution, ctx: RequestContext, *, expected_version: int) -> BusinessExecution:
        """Optimistic-locking save. Raises ConflictError on a version mismatch."""
        with self._store.lock:
            current = self._collection().get(execution.id)
            if current is None:
                raise NotFoundError(f"execution {execution.id} not found")
            if getattr(current, "version", 1) != expected_version:
                raise ConflictError(
                    "execution was modified concurrently",
                    details={"expected_version": expected_version, "actual_version": getattr(current, "version", 1)},
                )
            self._assert_scope(execution, ctx)
            self._collection()[execution.id] = copy.deepcopy(execution)
        return execution

    def find_by_idempotency_key(self, ctx: RequestContext, key: str) -> Optional[BusinessExecution]:
        return next(
            (e for e in self.list(ctx, predicate=lambda x: x.idempotency_key == key)), None
        )

    def list_by_status(self, ctx: RequestContext, status: ExecutionStatus) -> list[BusinessExecution]:
        return self.list(ctx, predicate=lambda e: e.status == status)

    def list_dispatchable(self, ctx: RequestContext) -> list[BusinessExecution]:
        return self.list(ctx, predicate=lambda e: e.status == ExecutionStatus.QUEUED)

    def list_active(self, ctx: RequestContext) -> list[BusinessExecution]:
        active = {
            ExecutionStatus.CREATED, ExecutionStatus.QUEUED, ExecutionStatus.BLOCKED,
            ExecutionStatus.WAITING_APPROVAL, ExecutionStatus.RUNNING,
            ExecutionStatus.PAUSED, ExecutionStatus.RETRYING,
        }
        return self.list(ctx, predicate=lambda e: e.status in active)
