"""Knowledge repository."""

from __future__ import annotations

from backend.domain.base_repository import DomainRepository
from backend.services.knowledge_service.models import KnowledgeDocument


class InMemoryKnowledgeRepository(DomainRepository[KnowledgeDocument]):
    collection_name = "knowledge_documents"
