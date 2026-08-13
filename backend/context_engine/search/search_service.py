"""Unified semantic search."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from backend.context_engine.knowledge.search import KnowledgeSearch
from backend.context_engine.memory.service import MemoryFoundation
from backend.core.context import RequestContext


@dataclass
class SearchResult:
    source: str          # "memory" | "knowledge"
    id: str
    title: str
    snippet: str
    score: float

    def to_dict(self) -> dict[str, Any]:
        return {
            "source": self.source, "id": self.id, "title": self.title,
            "snippet": self.snippet, "score": self.score,
        }


class SemanticSearch:
    def __init__(self, *, memory: MemoryFoundation, knowledge: KnowledgeSearch) -> None:
        self._memory = memory
        self._knowledge = knowledge

    def search(self, ctx: RequestContext, query: str, *, top_k: int = 8) -> list[SearchResult]:
        results: list[SearchResult] = []

        for recalled in self._memory.recall(ctx, query, top_k=top_k):
            results.append(SearchResult(
                source="memory", id=recalled.record.id,
                title=recalled.record.kind.value,
                snippet=recalled.record.content[:160], score=recalled.score,
            ))

        for hit in self._knowledge.search(ctx, query, top_k=top_k):
            results.append(SearchResult(
                source="knowledge", id=hit.document.id, title=hit.document.title,
                snippet=hit.document.summary[:160], score=hit.score,
            ))

        results.sort(key=lambda r: r.score, reverse=True)
        return results[:top_k]
