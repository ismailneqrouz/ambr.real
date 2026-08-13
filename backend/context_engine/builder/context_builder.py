"""Context Builder."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Optional

from backend.context_engine.cache.context_cache import ContextCache
from backend.context_engine.events import ContextEvents
from backend.context_engine.graph.graph_service import GraphService
from backend.context_engine.knowledge.search import KnowledgeSearch
from backend.context_engine.memory.service import MemoryFoundation
from backend.core.context import RequestContext
from backend.core.logging import get_logger
from backend.services.context_service import ContextService
from backend.services.event_service import EventService

logger = get_logger("ambr.context.builder")

# Resolves an entity to a plain summary dict, or None if not visible/found.
EntityResolver = Callable[[RequestContext, str, str], Optional[dict[str, Any]]]
# Returns recent timeline entries (list of dicts) for an entity.
TimelineResolver = Callable[[RequestContext, str, str], list[dict[str, Any]]]


@dataclass
class GroundedContext:
    subject: dict[str, Any]
    subject_type: str
    subject_id: str
    base: dict[str, Any] = field(default_factory=dict)        # config/features/permissions
    related: dict[str, list[dict[str, Any]]] = field(default_factory=dict)  # by type
    graph: dict[str, Any] = field(default_factory=dict)
    timeline: list[dict[str, Any]] = field(default_factory=list)
    memories: list[dict[str, Any]] = field(default_factory=list)
    knowledge: list[dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "subject": self.subject,
            "subject_type": self.subject_type,
            "subject_id": self.subject_id,
            "base": self.base,
            "related": self.related,
            "graph": self.graph,
            "timeline": self.timeline,
            "memories": self.memories,
            "knowledge": self.knowledge,
        }


class ContextBuilder:
    def __init__(
        self,
        *,
        context_service: ContextService,
        graph: GraphService,
        memory: MemoryFoundation,
        knowledge: KnowledgeSearch,
        cache: ContextCache,
        events: EventService,
        entity_resolver: EntityResolver,
        timeline_resolver: TimelineResolver,
    ) -> None:
        self._context = context_service
        self._graph = graph
        self._memory = memory
        self._knowledge = knowledge
        self._cache = cache
        self._events = events
        self._resolve_entity = entity_resolver
        self._resolve_timeline = timeline_resolver

    def build(
        self,
        ctx: RequestContext,
        *,
        entity_type: str,
        entity_id: str,
        query: Optional[str] = None,
        depth: int = 1,
        use_cache: bool = True,
    ) -> GroundedContext:
        tenant, workspace = ctx.require_tenant(), ctx.require_workspace()
        if use_cache:
            cached = self._cache.get(tenant, workspace, entity_type, entity_id)
            if cached is not None:
                return _from_dict(cached)

        subject = self._resolve_entity(ctx, entity_type, entity_id) or {"id": entity_id}
        subject_text = query or " ".join(str(v) for v in subject.values() if isinstance(v, (str, int, float)))

        # Business graph around the subject.
        subgraph = self._graph.subgraph(ctx, entity_type, entity_id, depth=depth)
        related: dict[str, list[dict[str, Any]]] = {}
        for node in subgraph.nodes:
            if node["type"] == entity_type and node["id"] == entity_id:
                continue
            summary = self._resolve_entity(ctx, node["type"], node["id"])
            if summary is not None:
                related.setdefault(node["type"], []).append(summary)

        # Recent timeline (best-effort; requires can_view_timeline).
        try:
            timeline = self._resolve_timeline(ctx, entity_type, entity_id)
        except Exception:  # noqa: BLE001 - context building must not fail on a missing perm
            timeline = []

        # Relevant semantic memories + knowledge.
        try:
            memories = [
                {"id": r.record.id, "content": r.record.content, "kind": r.record.kind.value, "score": r.score}
                for r in self._memory.recall(ctx, subject_text, top_k=5, subject_type=None)
            ]
        except Exception:  # noqa: BLE001
            memories = []
        try:
            knowledge = [
                {"id": h.document.id, "title": h.document.title, "summary": h.document.summary, "score": h.score}
                for h in self._knowledge.search(ctx, subject_text, top_k=5)
            ]
        except Exception:  # noqa: BLE001
            knowledge = []

        grounded = GroundedContext(
            subject=subject, subject_type=entity_type, subject_id=entity_id,
            base=self._base(ctx), related=related, graph=subgraph.to_dict(),
            timeline=timeline, memories=memories, knowledge=knowledge,
        )
        if use_cache:
            self._cache.set(tenant, workspace, entity_type, entity_id, grounded.to_dict())
        self._events.publish(ctx, ContextEvents.CONTEXT_BUILT, {"entity_type": entity_type, "id": entity_id})
        return grounded

    def _base(self, ctx: RequestContext) -> dict[str, Any]:
        bundle = self._context.build_bundle(ctx)
        return {
            "config": bundle.config,
            "enabled_features": bundle.enabled_features,
            "permissions": bundle.permissions,
        }


def _from_dict(data: dict[str, Any]) -> GroundedContext:
    return GroundedContext(
        subject=data["subject"], subject_type=data["subject_type"], subject_id=data["subject_id"],
        base=data.get("base", {}), related=data.get("related", {}), graph=data.get("graph", {}),
        timeline=data.get("timeline", []), memories=data.get("memories", []),
        knowledge=data.get("knowledge", []),
    )
