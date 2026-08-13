"""Memory foundation service (interface prepared).

The Memory Foundation is where durable, cross-session knowledge lives — distinct
from a Session's `temporary_context`. This phase establishes the *contract* and
the isolation guarantees; the durable vector/graph-backed implementation arrives
in a later phase.

Two invariants are enforced here now, because they are architectural, not
implementation details:

  * Every memory read/write is tenant + workspace scoped and permission-gated
    (`can_access_memory` to read, `can_write_memory` to write).
  * Promotion from a session's temporary context to permanent memory is an
    explicit, audited call (`promote_from_session`) — never automatic.
"""

from __future__ import annotations

from typing import Any

from backend.core.context import RequestContext
from backend.events.types import EventType
from backend.security.permissions import Permission
from backend.services.audit_service import AuditService
from backend.services.event_service import EventService
from backend.services.permission_service import PermissionService


class MemoryService:
    def __init__(
        self,
        *,
        permissions: PermissionService,
        events: EventService,
        audit: AuditService,
    ) -> None:
        self._permissions = permissions
        self._events = events
        self._audit = audit
        # In-memory placeholder store, namespaced by (tenant, workspace).
        # Replaced by the vector/graph adapters in the Memory phase.
        self._store: dict[tuple[str, str], dict[str, Any]] = {}

    def _namespace(self, ctx: RequestContext) -> tuple[str, str]:
        return (ctx.require_tenant(), ctx.require_workspace())

    def read(self, ctx: RequestContext, key: str) -> Any:
        self._permissions.require(ctx, Permission.ACCESS_MEMORY.value)
        return self._store.get(self._namespace(ctx), {}).get(key)

    def write(self, ctx: RequestContext, key: str, value: Any, *, reason: str = "") -> None:
        self._permissions.require(ctx, Permission.WRITE_MEMORY.value)
        self._store.setdefault(self._namespace(ctx), {})[key] = value
        self._audit.record(
            ctx, action="memory.written", target_type="memory", target_id=key, reason=reason,
        )
        self._events.publish(ctx, EventType.MEMORY_UPDATED.value, {"key": key})

    def promote_from_session(
        self, ctx: RequestContext, *, session_temporary_context: dict[str, Any], keys: list[str]
    ) -> None:
        """Explicitly promote selected scratch keys into durable memory.

        This is the ONLY path from temporary to permanent memory, and it is
        audited. Nothing promotes session context implicitly.
        """
        self._permissions.require(ctx, Permission.WRITE_MEMORY.value)
        for key in keys:
            if key in session_temporary_context:
                self.write(ctx, key, session_temporary_context[key], reason="session promotion")
