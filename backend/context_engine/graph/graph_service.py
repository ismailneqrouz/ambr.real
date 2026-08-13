"""Graph query service."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
from typing import Any

from backend.core.context import RequestContext
from backend.domain.relationships import Relationship, RelationshipEngine


@dataclass
class Subgraph:
    root: dict[str, str]
    nodes: list[dict[str, str]] = field(default_factory=list)
    edges: list[dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {"root": self.root, "nodes": self.nodes, "edges": self.edges}


class GraphService:
    def __init__(self, *, relationships: RelationshipEngine) -> None:
        self._relationships = relationships

    def neighbors(self, ctx: RequestContext, entity_type: str, entity_id: str) -> list[Relationship]:
        return self._relationships.neighbors(ctx, entity_type, entity_id)

    def related_of_type(
        self, ctx: RequestContext, entity_type: str, entity_id: str, target_type: str
    ) -> list[str]:
        return self._relationships.related_of_type(ctx, entity_type, entity_id, target_type)

    def subgraph(
        self, ctx: RequestContext, entity_type: str, entity_id: str, *, depth: int = 1
    ) -> Subgraph:
        """Breadth-first traversal from a root entity out to `depth` hops."""
        root = {"type": entity_type, "id": entity_id}
        visited: set[tuple[str, str]] = {(entity_type, entity_id)}
        nodes: list[dict[str, str]] = [root]
        edges: list[dict[str, Any]] = []
        seen_edges: set[str] = set()

        queue: deque[tuple[str, str, int]] = deque([(entity_type, entity_id, 0)])
        while queue:
            t, i, d = queue.popleft()
            if d >= depth:
                continue
            for rel in self._relationships.neighbors(ctx, t, i):
                if rel.id not in seen_edges:
                    edges.append(rel.to_dict() | {"kind": rel.kind})
                    seen_edges.add(rel.id)
                # Determine the "other" end of this edge.
                other = (
                    (rel.to_type, rel.to_id)
                    if (rel.from_type == t and rel.from_id == i)
                    else (rel.from_type, rel.from_id)
                )
                if other not in visited:
                    visited.add(other)
                    nodes.append({"type": other[0], "id": other[1]})
                    queue.append((other[0], other[1], d + 1))
        return Subgraph(root=root, nodes=nodes, edges=edges)
