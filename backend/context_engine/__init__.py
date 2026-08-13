"""AMBR Context & Memory Engine (Phase 3).

The layer that sits between the Phase 2 business data and the Phase 4 AI Control
Plane. It turns raw CRM records into *grounded, retrievable context* an external
agent can reason over — without AMBR doing any reasoning itself.

What it provides:

* Vector Abstraction   — a real, in-memory, tenant-scoped vector store (cosine
                         search) behind a swappable interface (Pinecone/Qdrant
                         later). `vector/`
* Embeddings           — a deterministic, dependency-free local text vectorizer
                         (lexical feature hashing). NOT a neural model and NOT
                         "AI" — a legitimate utility. A real embedding model
                         plugs in through the same `EmbeddingProvider` interface
                         (and would be a registered external Tool in Phase 4).
                         `embeddings/`
* Semantic Memory      — long-term, embedded memory with recall-by-relevance,
                         distinct from Phase 1's working key-value MemoryService.
                         `memory/`
* Knowledge Foundation — chunk + embed + retrieve over Phase 2 knowledge docs.
                         `knowledge/`
* Graph Abstraction    — a query layer (neighbors, subgraph) over the Phase 2
                         RelationshipEngine, mapping to Neo4j later. `graph/`
* Semantic Search      — unified relevance search across memory + knowledge.
                         `search/`
* Context Cache        — TTL cache of assembled context, event-invalidated.
                         `cache/`
* Context Builder      — assembles entity-grounded context (the entity, its
                         graph, timeline, relevant memories & knowledge). `builder/`
* AI Request Builder   — shapes grounded context into the grounding object the
                         AI Control Plane firewalls and packages. `builder/`

The Context Engine feeds Phase 4: its grounded context becomes the (firewalled)
context inside the AIExecutionPackage handed to CrewAI.
"""

from backend.context_engine.engine import ContextEngine, build_context_engine

__all__ = ["ContextEngine", "build_context_engine"]
