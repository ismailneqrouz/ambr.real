"""Knowledge indexing + semantic search."""

from __future__ import annotations

from dataclasses import dataclass

from backend.context_engine.embeddings.provider import EmbeddingProvider
from backend.context_engine.events import ContextEvents
from backend.context_engine.vector.store import VectorRecord, VectorStore
from backend.core.context import RequestContext
from backend.services.event_service import EventService
from backend.services.knowledge_service.models import KnowledgeDocument, KnowledgeStatus
from backend.services.knowledge_service.service import KnowledgeService

_COLLECTION = "knowledge"


@dataclass
class KnowledgeHit:
    document: KnowledgeDocument
    score: float


class KnowledgeSearch:
    def __init__(
        self,
        *,
        knowledge: KnowledgeService,
        vectors: VectorStore,
        embedder: EmbeddingProvider,
        events: EventService,
    ) -> None:
        self._knowledge = knowledge
        self._vectors = vectors
        self._embedder = embedder
        self._events = events

    def _namespace(self, ctx: RequestContext) -> str:
        return f"{ctx.require_tenant()}:{ctx.require_workspace()}:{_COLLECTION}"

    @staticmethod
    def _doc_text(doc: KnowledgeDocument) -> str:
        return " ".join([doc.title, doc.summary, " ".join(doc.tags), doc.doc_type])

    def index(self, ctx: RequestContext) -> int:
        """(Re)index the workspace's published documents. Idempotent."""
        docs = [
            d for d in self._knowledge.list(ctx)
            if d.status != KnowledgeStatus.ARCHIVED
        ]
        namespace = self._namespace(ctx)
        for doc in docs:
            self._vectors.upsert(
                namespace,
                VectorRecord(
                    id=doc.id,
                    vector=self._embedder.embed(self._doc_text(doc)),
                    metadata={"title": doc.title, "doc_type": doc.doc_type},
                ),
            )
        self._events.publish(ctx, ContextEvents.KNOWLEDGE_INDEXED, {"count": len(docs)})
        return len(docs)

    def search(self, ctx: RequestContext, query: str, *, top_k: int = 5) -> list[KnowledgeHit]:
        # Self-indexing: ensure the current documents are embedded, then query.
        self.index(ctx)
        hits = self._vectors.query(self._namespace(ctx), self._embedder.embed(query), top_k=top_k)
        results: list[KnowledgeHit] = []
        for hit in hits:
            doc = self._knowledge.find(ctx, hit.id)
            if doc:
                results.append(KnowledgeHit(document=doc, score=hit.score))
        return results
