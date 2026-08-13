"""Campaign model + lifecycle states."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Optional

from backend.domain.base_entity import DomainEntity


class CampaignStatus:
    DRAFT = "DRAFT"
    READY = "READY"
    RUNNING = "RUNNING"
    PAUSED = "PAUSED"
    COMPLETED = "COMPLETED"


class CampaignType:
    EMAIL = "email"
    LINKEDIN = "linkedin"
    CALLING = "calling"
    CONTENT = "content"
    AI = "ai"


@dataclass
class Campaign(DomainEntity):
    name: str = ""
    type: str = CampaignType.EMAIL
    owner: Optional[str] = None

    target_audience: dict[str, Any] = field(default_factory=dict)  # filter criteria
    lead_ids: list[str] = field(default_factory=list)
    channels: list[str] = field(default_factory=list)
    messages: list[dict[str, Any]] = field(default_factory=list)
    objectives: dict[str, Any] = field(default_factory=dict)
    metrics: dict[str, Any] = field(default_factory=dict)  # sent, opened, replied, ...
