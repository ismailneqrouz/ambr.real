"""ContextEngine aggregate + builder.

Composes the Phase 3 services and wires the domain-backed resolvers the Context
Builder needs (entity summaries + timelines) without the engine importing domain
services directly — the resolvers are closures supplied by the composition root.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Optional

from backend.context_engine.builder.context_builder import ContextBuilder
from backend.context_engine.builder.request_builder import AIRequestBuilder
from backend.context_engine.cache.context_cache import ContextCache
from backend.context_engine.embeddings.provider import EmbeddingProvider, LocalHashingEmbedder
from backend.context_engine.graph.graph_service import GraphService
from backend.context_engine.knowledge.search import KnowledgeSearch
from backend.context_engine.memory.repository import InMemoryMemoryRepository
from backend.context_engine.memory.service import MemoryFoundation
from backend.context_engine.search.search_service import SemanticSearch
from backend.context_engine.vector.store import InMemoryVectorStore, VectorStore
from backend.core.context import RequestContext
from backend.core.logging import get_logger
from backend.repositories.base import InMemoryStore
from backend.sdk.domain_sdk import DomainSDK
from backend.services.context_service import ContextService
from backend.services.event_service import EventService
from backend.services.permission_service import PermissionService

logger = get_logger("ambr.context.engine")


@dataclass
class ContextEngine:
    embedder: EmbeddingProvider
    vectors: VectorStore
    graph: GraphService
    memory: MemoryFoundation
    knowledge: KnowledgeSearch
    search: SemanticSearch
    cache: ContextCache
    builder: ContextBuilder
    requests: AIRequestBuilder


# --- domain resolution helpers -----------------------------------------------

_ENTITY_SERVICE_ATTR = {
    "lead": "leads",
    "company": "companies",
    "contact": "contacts",
    "deal": "deals",
    "client": "clients",
    "campaign": "campaigns",
    "meeting": "meetings",
    "task": "tasks",
}


def _summarize(entity: Any, entity_type: str) -> dict[str, Any]:
    """Project a domain entity to a compact, safe summary dict."""
    keep = [
        "id", "name", "title", "status", "stage", "industry", "domain", "email",
        "role", "value", "priority", "source", "company_id", "owner",
        "lead_score", "intent_score", "fit_score",
    ]
    out: dict[str, Any] = {"type": entity_type}
    for attr in keep:
        if hasattr(entity, attr):
            value = getattr(entity, attr)
            if value is not None and not callable(value):
                out[attr] = value
    return out


def build_context_engine(
    *,
    store: InMemoryStore,
    permissions: PermissionService,
    events: EventService,
    context_service: ContextService,
    domains: DomainSDK,
    embedder: Optional[EmbeddingProvider] = None,
    cache_ttl_seconds: int = 60,
) -> ContextEngine:
    embedder = embedder or LocalHashingEmbedder()
    vectors: VectorStore = InMemoryVectorStore()

    memory = MemoryFoundation(
        repository=InMemoryMemoryRepository(store), vectors=vectors, embedder=embedder,
        permissions=permissions, events=events,
    )
    knowledge = KnowledgeSearch(
        knowledge=domains.knowledge, vectors=vectors, embedder=embedder, events=events
    )
    graph = GraphService(relationships=domains.relationships)
    search = SemanticSearch(memory=memory, knowledge=knowledge)
    cache = ContextCache(ttl_seconds=cache_ttl_seconds)

    # Resolvers close over the domain SDK; failures degrade to None/[] so context
    # building never breaks on a missing permission or entity.
    def resolve_entity(ctx: RequestContext, entity_type: str, entity_id: str) -> Optional[dict[str, Any]]:
        attr = _ENTITY_SERVICE_ATTR.get(entity_type)
        if not attr:
            return None
        service = getattr(domains, attr, None)
        if service is None:
            return None
        try:
            entity = service.find(ctx, entity_id)
        except Exception:  # noqa: BLE001
            return None
        return _summarize(entity, entity_type) if entity else None

    def resolve_timeline(ctx: RequestContext, entity_type: str, entity_id: str) -> list[dict[str, Any]]:
        try:
            return [e.to_dict() for e in domains.timeline.for_entity(ctx, entity_type, entity_id)][-10:]
        except Exception:  # noqa: BLE001
            return []

    builder = ContextBuilder(
        context_service=context_service, graph=graph, memory=memory, knowledge=knowledge,
        cache=cache, events=events, entity_resolver=resolve_entity, timeline_resolver=resolve_timeline,
    )
    requests = AIRequestBuilder(context_builder=builder)

    return ContextEngine(
        embedder=embedder, vectors=vectors, graph=graph, memory=memory, knowledge=knowledge,
        search=search, cache=cache, builder=builder, requests=requests,
    )
