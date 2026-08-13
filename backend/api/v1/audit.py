"""Audit endpoints — read the tenant's compliance trail (gated)."""

from __future__ import annotations

from fastapi import APIRouter, Depends

from backend.api.dependencies import get_kernel, require_permission
from backend.bootstrap import Kernel
from backend.core.context import RequestContext
from backend.schemas.platform import AuditRecordOut
from backend.security.permissions import Permission

router = APIRouter(prefix="/audit", tags=["audit"])


@router.get("", response_model=list[AuditRecordOut])
def list_audit(
    limit: int = 100,
    ctx: RequestContext = Depends(require_permission(Permission.VIEW_AUDIT_LOG.value)),
    kernel: Kernel = Depends(get_kernel),
) -> list[AuditRecordOut]:
    return [
        AuditRecordOut(
            id=r.id, action=r.action, actor_id=r.actor_id, timestamp=r.timestamp,
            target_type=r.target_type, target_id=r.target_id, reason=r.reason,
        )
        for r in kernel.sdk.audit.recent(ctx, limit=limit)
    ]
