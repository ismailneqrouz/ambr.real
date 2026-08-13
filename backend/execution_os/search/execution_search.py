"""Execution Search (Part 17).

Query executions by many dimensions — entity, type, status, queue, user,
automation, workflow, errors, duration, date. All queries are workspace-scoped
(via the repository) and permission-gated.
"""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from backend.core.context import RequestContext
from backend.execution_os.models import BusinessExecution
from backend.execution_os.repository import InMemoryExecutionOSRepository
from backend.security.permissions import Permission
from backend.services.permission_service import PermissionService


class ExecutionSearch:
    def __init__(
        self, *, repository: InMemoryExecutionOSRepository, permissions: PermissionService
    ) -> None:
        self._repo = repository
        self._permissions = permissions

    def search(
        self,
        ctx: RequestContext,
        *,
        entity_type: Optional[str] = None,
        entity_id: Optional[str] = None,
        execution_type: Optional[str] = None,
        status: Optional[str] = None,
        queue: Optional[str] = None,
        created_by: Optional[str] = None,
        automation_id: Optional[str] = None,
        workflow_reference: Optional[str] = None,
        has_error: Optional[bool] = None,
        min_duration_ms: Optional[int] = None,
        since: Optional[datetime] = None,
        limit: int = 100,
    ) -> list[BusinessExecution]:
        self._permissions.require(ctx, Permission.VIEW_EXECUTIONS.value)

        def _matches(e: BusinessExecution) -> bool:
            if entity_type and e.entity_type != entity_type:
                return False
            if entity_id and e.entity_id != entity_id:
                return False
            if execution_type and e.execution_type != execution_type:
                return False
            if status and e.status.value != status:
                return False
            if queue and e.queue != queue:
                return False
            if created_by and e.created_by != created_by:
                return False
            if automation_id and e.automation_id != automation_id:
                return False
            if workflow_reference and e.workflow_reference != workflow_reference:
                return False
            if has_error is not None and bool(e.error) != has_error:
                return False
            if min_duration_ms is not None and e.execution_time_ms < min_duration_ms:
                return False
            if since is not None and e.created_at < since:
                return False
            return True

        results = self._repo.list(ctx, predicate=_matches)
        results.sort(key=lambda e: e.created_at, reverse=True)
        return results[:limit]
