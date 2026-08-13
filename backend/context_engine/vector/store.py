"""In-memory vector store."""

from __future__ import annotations

import threading
from dataclasses import dataclass, field
from typing import Any, Optional, Protocol, Sequence

from backend.context_engine.embeddings.provider import cosine_similarity


@dataclass
class VectorRecord:
    id: str
    vector: list[float]
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class VectorHit:
    id: str
    score: float
    metadata: dict[str, Any]


class VectorStore(Protocol):
    def upsert(self, namespace: str, record: VectorRecord) -> None: ...
    def query(
        self, namespace: str, vector: Sequence[float], *, top_k: int = 10,
        where: Optional[dict[str, Any]] = None,
    ) -> list[VectorHit]: ...
    def delete(self, namespace: str, record_id: str) -> None: ...
    def count(self, namespace: str) -> int: ...


class InMemoryVectorStore:
    """Exact-search in-memory vector store. Namespaced, thread-safe.

    Exact (brute-force) search is correct and fine at foundation scale; an ANN
    index (HNSW/IVF) lives behind the same interface in the external adapter.
    """

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._namespaces: dict[str, dict[str, VectorRecord]] = {}

    def upsert(self, namespace: str, record: VectorRecord) -> None:
        with self._lock:
            self._namespaces.setdefault(namespace, {})[record.id] = record

    def query(
        self,
        namespace: str,
        vector: Sequence[float],
        *,
        top_k: int = 10,
        where: Optional[dict[str, Any]] = None,
    ) -> list[VectorHit]:
        with self._lock:
            records = list(self._namespaces.get(namespace, {}).values())
        hits: list[VectorHit] = []
        for rec in records:
            if where and any(rec.metadata.get(k) != v for k, v in where.items()):
                continue
            score = cosine_similarity(vector, rec.vector)
            hits.append(VectorHit(id=rec.id, score=round(score, 6), metadata=rec.metadata))
        hits.sort(key=lambda h: h.score, reverse=True)
        return hits[:top_k]

    def delete(self, namespace: str, record_id: str) -> None:
        with self._lock:
            ns = self._namespaces.get(namespace)
            if ns:
                ns.pop(record_id, None)

    def count(self, namespace: str) -> int:
        with self._lock:
            return len(self._namespaces.get(namespace, {}))
