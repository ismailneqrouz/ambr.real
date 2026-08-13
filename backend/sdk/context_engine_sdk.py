"""Context Engine SDK (Phase 3).

Extends AMBR's internal language with the Context & Memory surface, grouped under
`sdk.context_engine`: semantic memory, knowledge search, graph queries, unified
semantic search, and grounded-context assembly. Every method takes an explicit
RequestContext.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Optional

from backend.context_engine.engine import ContextEngine
from backend.core.context import RequestContext


class SemanticMemoryNamespace:
    def __init__(self, engine: ContextEngine) -> None:
        self._e = engine

    def remember(self, ctx: RequestContext, *, content: str, **kwargs: Any):
        return self._e.memory.remember(ctx, content=content, **kwargs)

    def recall(self, ctx: RequestContext, query: str, **kwargs: Any):
        return self._e.memory.recall(ctx, query, **kwargs)

    def forget(self, ctx: RequestContext, memory_id: str) -> None:
        self._e.memory.forget(ctx, memory_id)

    def for_subject(self, ctx: RequestContext, subject_type: str, subject_id: str):
        return self._e.memory.for_subject(ctx, subject_type, subject_id)


class KnowledgeSearchNamespace:
    def __init__(self, engine: ContextEngine) -> None:
        self._e = engine

    def search(self, ctx: RequestContext, query: str, *, top_k: int = 5):
        return self._e.knowledge.search(ctx, query, top_k=top_k)

    def index(self, ctx: RequestContext) -> int:
        return self._e.knowledge.index(ctx)


class GraphNamespace:
    def __init__(self, engine: ContextEngine) -> None:
        self._e = engine

    def neighbors(self, ctx: RequestContext, entity_type: str, entity_id: str):
        return self._e.graph.neighbors(ctx, entity_type, entity_id)

    def subgraph(self, ctx: RequestContext, entity_type: str, entity_id: str, *, depth: int = 1):
        return self._e.graph.subgraph(ctx, entity_type, entity_id, depth=depth)

    def related_of_type(self, ctx: RequestContext, entity_type: str, entity_id: str, target_type: str):
        return self._e.graph.related_of_type(ctx, entity_type, entity_id, target_type)


class SearchNamespace:
    def __init__(self, engine: ContextEngine) -> None:
        self._e = engine

    def search(self, ctx: RequestContext, query: str, *, top_k: int = 8):
        return self._e.search.search(ctx, query, top_k=top_k)


class GroundedContextNamespace:
    def __init__(self, engine: ContextEngine) -> None:
        self._e = engine

    def build(self, ctx: RequestContext, *, entity_type: str, entity_id: str, query: Optional[str] = None, depth: int = 1):
        return self._e.builder.build(ctx, entity_type=entity_type, entity_id=entity_id, query=query, depth=depth)

    def grounding(self, ctx: RequestContext, *, entity_type: str, entity_id: str, query: Optional[str] = None, depth: int = 1):
        return self._e.requests.build_grounding(ctx, entity_type=entity_type, entity_id=entity_id, query=query, depth=depth)


@dataclass
class ContextEngineSDK:
    memory: SemanticMemoryNamespace
    knowledge: KnowledgeSearchNamespace
    graph: GraphNamespace
    search: SearchNamespace
    context: GroundedContextNamespace


def build_context_engine_sdk(engine: ContextEngine) -> ContextEngineSDK:
    return ContextEngineSDK(
        memory=SemanticMemoryNamespace(engine),
        knowledge=KnowledgeSearchNamespace(engine),
        graph=GraphNamespace(engine),
        search=SearchNamespace(engine),
        context=GroundedContextNamespace(engine),
    )
