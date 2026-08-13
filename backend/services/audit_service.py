"""Audit service.

Records the compliance-grade "who did what, when, where, old->new, why" trail.
Every sensitive action in AMBR calls `record(...)`. Reads are permission-gated
(only holders of `can_view_audit_log`) and always tenant-scoped.
"""

from __future__ import annotations

from typing import Any, Optional

from backend.core.context import RequestContext
from backend.core.ids import new_id
from backend.models import AuditRecord
from backend.repositories.memory.platform import InMemoryAuditRepository


class AuditService:
    def __init__(self, repository: InMemoryAuditRepository) -> None:
        self._repository = repository

    def record(
        self,
        ctx: RequestContext,
        *,
        action: str,
        target_type: Optional[str] = None,
        target_id: Optional[str] = None,
        old_value: Any = None,
        new_value: Any = None,
        reason: Optional[str] = None,
        metadata: Optional[dict[str, Any]] = None,
    ) -> AuditRecord:
        record = AuditRecord(
            id=new_id("audit"),
            action=action,
            actor_id=ctx.actor.id if ctx.actor else None,
            tenant_id=ctx.tenant_id,
            workspace_id=ctx.workspace_id,
            target_type=target_type,
            target_id=target_id,
            old_value=old_value,
            new_value=new_value,
            reason=reason,
            request_id=ctx.request_id,
            metadata=metadata or {},
        )
        return self._repository.append(record)

    def list_recent(self, ctx: RequestContext, *, limit: int = 100) -> list[AuditRecord]:
        tenant = ctx.require_tenant()
        return self._repository.list_for_tenant(tenant, limit=limit)
