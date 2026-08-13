"""Execution History — append-only, never overwritten (Part 14).

Every meaningful moment of an execution is appended as an immutable `HistoryEntry`
(status change, input, output, human decision, error, cost, event). This is the
event-sourcing-friendly record: replaying a history reconstructs the execution's
life. History is tenant/workspace scoped and kept forever.
"""

from __future__ import annotations

import copy
import threading
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Optional

from backend.core.context import RequestContext
from backend.core.ids import new_id


@dataclass
class HistoryEntry:
    id: str
    execution_id: str
    tenant_id: str
    workspace_id: Optional[str]
    kind: str                       # "status_change" | "input" | "output" | "decision" | "error" | "cost" | "event"
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    actor: Optional[str] = None
    data: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id, "execution_id": self.execution_id, "kind": self.kind,
            "timestamp": self.timestamp.isoformat(), "actor": self.actor, "data": self.data,
        }


class ExecutionHistory:
    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._entries: list[HistoryEntry] = []

    def record(
        self,
        ctx: RequestContext,
        *,
        execution_id: str,
        kind: str,
        data: Optional[dict[str, Any]] = None,
    ) -> HistoryEntry:
        entry = HistoryEntry(
            id=new_id("hist"), execution_id=execution_id, tenant_id=ctx.require_tenant(),
            workspace_id=ctx.workspace_id, kind=kind, actor=ctx.actor.id if ctx.actor else None,
            data=data or {},
        )
        with self._lock:
            self._entries.append(copy.deepcopy(entry))
        return entry

    def for_execution(self, ctx: RequestContext, execution_id: str) -> list[HistoryEntry]:
        tenant = ctx.require_tenant()
        with self._lock:
            entries = [
                copy.deepcopy(e) for e in self._entries
                if e.execution_id == execution_id and e.tenant_id == tenant
            ]
        entries.sort(key=lambda e: e.timestamp)
        return entries
