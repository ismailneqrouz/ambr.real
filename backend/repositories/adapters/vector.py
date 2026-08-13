"""Vector database adapter surface (prepared).

Backs embeddings for the Memory Foundation and knowledge retrieval. Every vector
is namespaced by `tenant_id` + `workspace_id` (as a collection/namespace or a
metadata filter) so semantic search can never surface another tenant's memory.
Concrete backend (pgvector / Qdrant / Weaviate / Pinecone) is chosen later; this
interface is deliberately backend-agnostic.
"""

from __future__ import annotations

from typing import Any, Sequence


class VectorRecord:
    def __init__(self, id: str, embedding: Sequence[float], metadata: dict[str, Any]) -> None:
        self.id = id
        self.embedding = list(embedding)
        self.metadata = metadata


class VectorAdapter:
    def __init__(self, config: dict[str, Any]) -> None:
        self.config = config

    async def upsert(self, namespace: str, records: Sequence[VectorRecord]) -> None:  # pragma: no cover
        raise NotImplementedError(
            "VectorAdapter is prepared but not implemented in the foundation phase"
        )

    async def query(
        self, namespace: str, embedding: Sequence[float], *, top_k: int = 10
    ) -> list[VectorRecord]:  # pragma: no cover - stub
        raise NotImplementedError
