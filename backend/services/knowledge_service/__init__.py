"""Knowledge service — structured knowledge documents (retrieval-ready).

Owns knowledge documents (battlecards, ICP definitions, playbooks). Content lives
behind the Object Storage abstraction; this service owns the structured record and
its metadata. Embeddings for semantic retrieval are added later via the Vector
adapter — the record already carries an `embedding_status` seam for that.
"""

from backend.services.knowledge_service.models import KnowledgeDocument
from backend.services.knowledge_service.repository import InMemoryKnowledgeRepository
from backend.services.knowledge_service.service import KnowledgeService

__all__ = ["KnowledgeDocument", "InMemoryKnowledgeRepository", "KnowledgeService"]
