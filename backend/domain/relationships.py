"""Relationship engine foundation (Part 14).

Business objects form a graph: Company → Contact → Lead → Deal → Campaign →
Communication → Meeting → Task. Rather than hardcode foreign keys everywhere, a
generic, directed `Relationship` edge records that two entities are connected and
how. This is the seam that later maps onto Neo4j — the interface stays the same,
only the adapter changes.

All edges are tenant + workspace scoped, so relationship traversal can never
cross an isolation boundary.
"""

from __future__ import annotations

import threading
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Optional

from backend.core.context import RequestContext
from backend.core.ids import new_id


@dataclass
class Relationship:
    id: str
    tenant_id: str
    workspace_id: str
    from_type: str
    from_id: str
    to_type: str
    to_id: str
    kind: str  # e.g. "employs", "owns", "belongs_to", "targets", "about"
    created_by: Optional[str] = None
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "from": {"type": self.from_type, "id": self.from_id},
            "to": {"type": self.to_type, "id": self.to_id},
            "kind": self.kind,
        }


class RelationshipEngine:
    """In-memory directed relationship store (Neo4j adapter lands later).

    The public surface is intentionally small and graph-shaped: `relate`,
    `neighbors`, `related_of_type`, `unrelate`. Domain services call `relate`
    when they create linked objects (e.g. a Lead relates a Company and Contact).
    """

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._edges: dict[str, list[Relationship]] = {}  # keyed by (tenant, workspace)

    def _bucket(self, ctx: RequestContext) -> list[Relationship]:
        key = f"{ctx.require_tenant()}::{ctx.require_workspace()}"
        with self._lock:
            return self._edges.setdefault(key, [])

    def relate(
        self,
        ctx: RequestContext,
        *,
        from_type: str,
        from_id: str,
        to_type: str,
        to_id: str,
        kind: str,
    ) -> Relationship:
        rel = Relationship(
            id=new_id("rel"),
            tenant_id=ctx.require_tenant(),
            workspace_id=ctx.require_workspace(),
            from_type=from_type,
            from_id=from_id,
            to_type=to_type,
            to_id=to_id,
            kind=kind,
            created_by=ctx.actor.id if ctx.actor else None,
        )
        with self._lock:
            self._bucket(ctx).append(rel)
        return rel

    def neighbors(self, ctx: RequestContext, entity_type: str, entity_id: str) -> list[Relationship]:
        """All edges touching an entity, in either direction (within scope)."""
        with self._lock:
            return [
                r
                for r in self._bucket(ctx)
                if (r.from_type == entity_type and r.from_id == entity_id)
                or (r.to_type == entity_type and r.to_id == entity_id)
            ]

    def related_of_type(
        self, ctx: RequestContext, entity_type: str, entity_id: str, target_type: str
    ) -> list[str]:
        """Ids of entities of `target_type` connected to the given entity."""
        ids: set[str] = set()
        for r in self.neighbors(ctx, entity_type, entity_id):
            if r.from_type == entity_type and r.from_id == entity_id and r.to_type == target_type:
                ids.add(r.to_id)
            elif r.to_type == entity_type and r.to_id == entity_id and r.from_type == target_type:
                ids.add(r.from_id)
        return sorted(ids)

    def unrelate(self, ctx: RequestContext, relationship_id: str) -> None:
        with self._lock:
            bucket = self._bucket(ctx)
            self._edges_replace(ctx, [r for r in bucket if r.id != relationship_id])

    def _edges_replace(self, ctx: RequestContext, edges: list[Relationship]) -> None:
        key = f"{ctx.require_tenant()}::{ctx.require_workspace()}"
        self._edges[key] = edges
