"""Contact API schemas."""

from __future__ import annotations

from typing import Any, Optional

from pydantic import BaseModel, Field


class ContactCreate(BaseModel):
    name: str = Field(min_length=1)
    company_id: Optional[str] = None
    role: str = ""
    title: str = ""
    email: str = ""
    phone: str = ""
    location: str = ""
    department: str = ""
    decision_power: str = "unknown"


class ContactUpdate(BaseModel):
    name: Optional[str] = None
    role: Optional[str] = None
    title: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    department: Optional[str] = None
    decision_power: Optional[str] = None
    influence_level: Optional[float] = None
    relationship_strength: Optional[float] = None


class ContactOut(BaseModel):
    id: str
    company_id: Optional[str]
    name: str
    role: str
    title: str
    email: str
    phone: str
    location: str
    department: str
    decision_power: str
    influence_level: float
    relationship_strength: float
    social_profiles: dict[str, str]
    status: str
    version: int
    metadata: dict[str, Any]
