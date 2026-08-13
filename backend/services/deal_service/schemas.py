"""Deal API schemas."""

from __future__ import annotations

from datetime import date
from typing import Any, Optional

from pydantic import BaseModel, Field


class DealCreate(BaseModel):
    company_id: Optional[str] = None
    lead_id: Optional[str] = None
    owner: Optional[str] = None
    value: float = Field(default=0.0, ge=0)
    currency: str = "USD"
    probability: float = Field(default=0.0, ge=0, le=1)
    expected_close_date: Optional[date] = None


class DealUpdate(BaseModel):
    value: Optional[float] = Field(default=None, ge=0)
    probability: Optional[float] = Field(default=None, ge=0, le=1)
    expected_close_date: Optional[date] = None
    owner: Optional[str] = None


class DealStageChange(BaseModel):
    target_stage: str
    reason: str = ""


class DealOut(BaseModel):
    id: str
    company_id: Optional[str]
    lead_id: Optional[str]
    owner: Optional[str]
    stage: str
    value: float
    currency: str
    probability: float
    expected_close_date: Optional[date]
    version: int
    metadata: dict[str, Any]
