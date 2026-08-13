"""Timeline service."""

from __future__ import annotations

from typing import Any, Optional

from backend.core.context import RequestContext
from backend.core.ids import new_id
from backend.security.permissions import Permission
from backend.services.permission_service import PermissionService
from backend.services.timeline_service.models import TimelineEntry
from backend.services.timeline_service.repository import InMemoryTimelineRepository


class TimelineService:
    def __init__(
        self, *, repository: InMemoryTimelineRepository, permissions: PermissionService
    ) -> None:
        self._repo = repository
        self._permissions = permissions

    def record(
        self,
        ctx: RequestContext,
        *,
        entity_type: str,
        entity_id: str,
        event_type: str,
        metadata: Optional[dict[str, Any]] = None,
    ) -> TimelineEntry:
        """Append a timeline entry. Called by domain services on every action.

        Recording is not permission-gated (it is a side effect of an already
        authorized action); reading is.
        """
        entry = TimelineEntry(
            id=new_id("tl"),
            tenant_id=ctx.require_tenant(),
            workspace_id=ctx.require_workspace(),
            entity_type=entity_type,
            entity_id=entity_id,
            event_type=event_type,
            actor=ctx.actor.id if ctx.actor else None,
            metadata=metadata or {},
        )
        return self._repo.append(entry)

    def for_entity(
        self, ctx: RequestContext, entity_type: str, entity_id: str
    ) -> list[TimelineEntry]:
        self._permissions.require(ctx, Permission.VIEW_TIMELINE.value)
        return self._repo.list_for_entity(ctx, entity_type, entity_id)

    def recent(self, ctx: RequestContext, *, limit: int = 100) -> list[TimelineEntry]:
        self._permissions.require(ctx, Permission.VIEW_TIMELINE.value)
        return self._repo.list_recent(ctx, limit=limit)
