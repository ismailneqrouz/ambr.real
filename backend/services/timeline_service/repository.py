"""Timeline repository — append-only, tenant/workspace scoped.

Like events and audit, timeline entries are immutable facts, so the repository
exposes append + scoped queries rather than generic CRUD.
"""

from __future__ import annotations

import copy
import threading

from backend.core.context import RequestContext
from backend.services.timeline_service.models import TimelineEntry


class InMemoryTimelineRepository:
    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._entries: list[TimelineEntry] = []

    def append(self, entry: TimelineEntry) -> TimelineEntry:
        with self._lock:
            self._entries.append(copy.deepcopy(entry))
        return entry

    def list_for_entity(
        self, ctx: RequestContext, entity_type: str, entity_id: str, *, limit: int = 200
    ) -> list[TimelineEntry]:
        tenant = ctx.require_tenant()
        workspace = ctx.require_workspace()
        with self._lock:
            matched = [
                copy.deepcopy(e)
                for e in self._entries
                if e.tenant_id == tenant
                and e.workspace_id == workspace
                and e.entity_type == entity_type
                and e.entity_id == entity_id
            ]
        matched.sort(key=lambda e: e.timestamp)
        return matched[-limit:]

    def list_recent(self, ctx: RequestContext, *, limit: int = 100) -> list[TimelineEntry]:
        tenant = ctx.require_tenant()
        workspace = ctx.require_workspace()
        with self._lock:
            matched = [
                copy.deepcopy(e)
                for e in self._entries
                if e.tenant_id == tenant and e.workspace_id == workspace
            ]
        matched.sort(key=lambda e: e.timestamp)
        return matched[-limit:]
