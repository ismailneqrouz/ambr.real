"""Vector Abstraction.

`VectorStore` is the swappable interface; `InMemoryVectorStore` is a working
implementation (exact cosine search over stored vectors). Every vector lives in a
namespace derived from `tenant:workspace:collection`, so semantic search can never
surface another tenant's vectors. The external adapter (Pinecone/Qdrant/pgvector)
implements the same interface — see `repositories/adapters/vector.py` for the
prepared async binding.
"""

from backend.context_engine.vector.store import (
    InMemoryVectorStore,
    VectorHit,
    VectorRecord,
    VectorStore,
)

__all__ = ["VectorStore", "InMemoryVectorStore", "VectorRecord", "VectorHit"]
