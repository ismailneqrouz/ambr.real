"""Meeting API schemas."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, Field


class MeetingCreate(BaseModel):
    title: str = Field(min_length=1)
    participants: list[str] = Field(min_length=1)
    company_id: Optional[str] = None
    lead_id: Optional[str] = None
    deal_id: Optional[str] = None
    scheduled_at: Optional[datetime] = None
    duration_minutes: int = 30


class MeetingUpdate(BaseModel):
    title: Optional[str] = None
    scheduled_at: Optional[datetime] = None
    duration_minutes: Optional[int] = None
    notes: Optional[str] = None


class MeetingStateChange(BaseModel):
    target_state: str
    reason: str = ""


class MeetingOut(BaseModel):
    id: str
    title: str
    participants: list[str]
    company_id: Optional[str]
    lead_id: Optional[str]
    deal_id: Optional[str]
    scheduled_at: Optional[datetime]
    duration_minutes: int
    notes: str
    status: str
    version: int
    metadata: dict[str, Any]
