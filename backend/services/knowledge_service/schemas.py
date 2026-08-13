"""Knowledge API schemas."""

from __future__ import annotations

from typing import Any, Optional

from pydantic import BaseModel, Field


class KnowledgeCreate(BaseModel):
    title: str = Field(min_length=1)
    doc_type: str = "document"
    summary: str = ""
    source_url: str = ""
    tags: list[str] = Field(default_factory=list)


class KnowledgeUpdate(BaseModel):
    title: Optional[str] = None
    summary: Optional[str] = None
    tags: Optional[list[str]] = None


class KnowledgeStateChange(BaseModel):
    target_state: str
    reason: str = ""


class KnowledgeOut(BaseModel):
    id: str
    title: str
    doc_type: str
    summary: str
    source_url: str
    tags: list[str]
    embedding_status: str
    status: str
    version: int
    metadata: dict[str, Any]
