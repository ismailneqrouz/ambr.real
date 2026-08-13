"""Knowledge Foundation — semantic layer over Phase 2 knowledge documents.

Indexes each document's title/summary/tags into the vector store and answers
relevance queries. Reads go through the Phase 2 KnowledgeService (so
`can_view_knowledge` and tenant/workspace scope are enforced), then results are
ranked by embedding similarity. Document *bodies* live behind Object Storage;
this layer indexes the structured, in-memory fields available now, with a seam to
index chunked body text once storage retrieval lands.
"""

from backend.context_engine.knowledge.search import KnowledgeHit, KnowledgeSearch

__all__ = ["KnowledgeSearch", "KnowledgeHit"]
