"""Client API schemas."""

from __future__ import annotations

from typing import Any, Optional

from pydantic import BaseModel, Field


class ClientCreate(BaseModel):
    name: str = Field(min_length=1)
    company_id: Optional[str] = None
    industry: str = ""
    account_owner: Optional[str] = None


class ClientUpdate(BaseModel):
    name: Optional[str] = None
    industry: Optional[str] = None
    account_owner: Optional[str] = None
    health_score: Optional[float] = Field(default=None, ge=0, le=1)


class ClientStatusChange(BaseModel):
    target_status: str
    reason: str = ""


class ClientOut(BaseModel):
    id: str
    company_id: Optional[str]
    name: str
    industry: str
    account_owner: Optional[str]
    status: str
    health_score: float
    version: int
    metadata: dict[str, Any]
