"""Execution Snapshots (Part 15).

Captures a full, immutable copy of an execution at labeled checkpoints (before
approval, after approval, after retry, final) so an execution can be inspected or
replayed as it was at that moment. Supports future debugging and deterministic
replay.
"""

from __future__ import annotations

import copy
import threading
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

from backend.core.context import RequestContext
from backend.core.ids import new_id
from backend.execution_os.models import BusinessExecution


@dataclass
class ExecutionSnapshot:
    id: str
    execution_id: str
    tenant_id: str
    label: str
    taken_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    state: dict[str, Any] = field(default_factory=dict)   # serialized execution snapshot

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id, "execution_id": self.execution_id, "label": self.label,
            "taken_at": self.taken_at.isoformat(), "state": self.state,
        }


class SnapshotStore:
    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._snapshots: list[ExecutionSnapshot] = []

    def capture(self, ctx: RequestContext, execution: BusinessExecution, *, label: str) -> ExecutionSnapshot:
        snapshot = ExecutionSnapshot(
            id=new_id("snap"), execution_id=execution.id, tenant_id=ctx.require_tenant(),
            label=label, state=execution.to_summary() | {"inputs": copy.deepcopy(execution.inputs), "result": copy.deepcopy(execution.result)},
        )
        with self._lock:
            self._snapshots.append(snapshot)
        return snapshot

    def for_execution(self, ctx: RequestContext, execution_id: str) -> list[ExecutionSnapshot]:
        tenant = ctx.require_tenant()
        with self._lock:
            snaps = [
                copy.deepcopy(s) for s in self._snapshots
                if s.execution_id == execution_id and s.tenant_id == tenant
            ]
        snaps.sort(key=lambda s: s.taken_at)
        return snaps
