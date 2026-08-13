"""Task API schemas."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, Field


class TaskCreate(BaseModel):
    title: str = Field(min_length=1)
    description: str = ""
    owner: Optional[str] = None
    related_type: Optional[str] = None
    related_id: Optional[str] = None
    priority: str = "medium"
    deadline: Optional[datetime] = None


class TaskUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    owner: Optional[str] = None
    priority: Optional[str] = None
    deadline: Optional[datetime] = None


class TaskStateChange(BaseModel):
    target_state: str
    reason: str = ""


class TaskOut(BaseModel):
    id: str
    title: str
    description: str
    owner: Optional[str]
    related_type: Optional[str]
    related_id: Optional[str]
    priority: str
    deadline: Optional[datetime]
    status: str
    version: int
    metadata: dict[str, Any]
