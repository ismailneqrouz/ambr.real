"""Company API schemas."""

from __future__ import annotations

from typing import Any, Optional

from pydantic import BaseModel, Field


class CompanyCreate(BaseModel):
    name: str = Field(min_length=1)
    domain: str = ""
    industry: str = ""
    size: str = ""
    country: str = ""
    location: str = ""
    revenue_range: str = ""
    employees: Optional[int] = None
    website: str = ""
    description: str = ""
    market_segment: str = ""
    business_model: str = ""
    growth_stage: str = ""


class CompanyUpdate(BaseModel):
    name: Optional[str] = None
    industry: Optional[str] = None
    size: Optional[str] = None
    revenue_range: Optional[str] = None
    employees: Optional[int] = None
    description: Optional[str] = None
    market_segment: Optional[str] = None
    business_model: Optional[str] = None
    growth_stage: Optional[str] = None


class CompanyOut(BaseModel):
    id: str
    name: str
    domain: str
    industry: str
    size: str
    country: str
    location: str
    revenue_range: str
    employees: Optional[int]
    website: str
    description: str
    market_segment: str
    business_model: str
    growth_stage: str
    technology_stack: list[str]
    status: str
    version: int
    metadata: dict[str, Any]
