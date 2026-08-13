"""Knowledge validators."""

from __future__ import annotations

from backend.core.errors import ValidationError
from backend.services.knowledge_service.models import KnowledgeDocument


def validate_knowledge(doc: KnowledgeDocument) -> None:
    if not doc.title.strip():
        raise ValidationError("knowledge document title is required")
