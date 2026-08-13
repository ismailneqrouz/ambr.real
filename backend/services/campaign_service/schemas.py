"""Campaign API schemas."""

from __future__ import annotations

from typing import Any, Optional

from pydantic import BaseModel, Field


class CampaignCreate(BaseModel):
    name: str = Field(min_length=1)
    type: str = "email"
    owner: Optional[str] = None
    channels: list[str] = Field(default_factory=list)
    lead_ids: list[str] = Field(default_factory=list)
    objectives: dict[str, Any] = Field(default_factory=dict)


class CampaignUpdate(BaseModel):
    name: Optional[str] = None
    channels: Optional[list[str]] = None
    lead_ids: Optional[list[str]] = None
    objectives: Optional[dict[str, Any]] = None


class CampaignStateChange(BaseModel):
    target_state: str
    reason: str = ""


class CampaignOut(BaseModel):
    id: str
    name: str
    type: str
    owner: Optional[str]
    status: str
    channels: list[str]
    lead_ids: list[str]
    objectives: dict[str, Any]
    metrics: dict[str, Any]
    version: int
    metadata: dict[str, Any]
