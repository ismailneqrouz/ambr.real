"""Lead API schemas."""

from __future__ import annotations

from typing import Any, Optional

from pydantic import BaseModel, Field


class LeadCreate(BaseModel):
    company_id: Optional[str] = None
    contact_id: Optional[str] = None
    source: str = "manual"
    owner: Optional[str] = None
    priority: str = "medium"


class LeadUpdate(BaseModel):
    owner: Optional[str] = None
    priority: Optional[str] = None
    lead_score: Optional[float] = None
    intent_score: Optional[float] = None
    fit_score: Optional[float] = None
    engagement_score: Optional[float] = None


class LeadStateChange(BaseModel):
    target_state: str
    reason: str = ""


class LeadOut(BaseModel):
    id: str
    company_id: Optional[str]
    contact_id: Optional[str]
    source: str
    owner: Optional[str]
    status: str
    priority: str
    lead_score: float
    intent_score: float
    fit_score: float
    engagement_score: float
    version: int
    metadata: dict[str, Any]


class ScoreUpdate(BaseModel):
    """Scores are set by external agents; this is the ingestion shape."""

    lead_score: Optional[float] = Field(default=None, ge=0, le=1)
    intent_score: Optional[float] = Field(default=None, ge=0, le=1)
    fit_score: Optional[float] = Field(default=None, ge=0, le=1)
    engagement_score: Optional[float] = Field(default=None, ge=0, le=1)
    source: str = "ai"
