"""Knowledge document model + lifecycle states."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

from backend.domain.base_entity import DomainEntity


class KnowledgeStatus:
    DRAFT = "DRAFT"
    PUBLISHED = "PUBLISHED"
    ARCHIVED = "ARCHIVED"


class EmbeddingStatus:
    PENDING = "pending"
    EMBEDDED = "embedded"
    FAILED = "failed"


@dataclass
class KnowledgeDocument(DomainEntity):
    title: str = ""
    doc_type: str = "document"     # "document" | "battlecard" | "playbook" | "faq"
    summary: str = ""
    content_reference: Optional[str] = None  # object-storage key for the body
    source_url: str = ""
    tags: list[str] = field(default_factory=list)
    # Seam for the future Vector adapter; AMBR does not embed here.
    embedding_status: str = EmbeddingStatus.PENDING
