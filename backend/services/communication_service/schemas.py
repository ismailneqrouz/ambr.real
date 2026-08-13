"""Communication API schemas."""

from __future__ import annotations

from typing import Any, Optional

from pydantic import BaseModel


class CommunicationCreate(BaseModel):
    type: str = "email"
    direction: str = "outbound"
    sender: str = ""
    receiver: str = ""
    lead_id: Optional[str] = None
    company_id: Optional[str] = None
    contact_id: Optional[str] = None
    subject: str = ""
    content: str = ""
    duration_seconds: Optional[int] = None


class CommunicationStateChange(BaseModel):
    target_state: str
    reason: str = ""


class CommunicationOut(BaseModel):
    id: str
    type: str
    direction: str
    sender: str
    receiver: str
    lead_id: Optional[str]
    company_id: Optional[str]
    contact_id: Optional[str]
    subject: str
    content: str
    duration_seconds: Optional[int]
    status: str
    version: int
    metadata: dict[str, Any]
