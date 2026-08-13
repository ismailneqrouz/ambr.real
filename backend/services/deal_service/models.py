"""Deal model + lifecycle stages.

A Deal's lifecycle field is conventionally called its *stage*. We store it in the
inherited `status` field (so the generic state machine works unchanged) and
expose a `stage` alias for readability.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from typing import Any, Optional

from backend.domain.base_entity import DomainEntity


class DealStage:
    DISCOVERY = "DISCOVERY"
    QUALIFICATION = "QUALIFICATION"
    MEETING = "MEETING"
    PROPOSAL = "PROPOSAL"
    NEGOTIATION = "NEGOTIATION"
    CLOSED_WON = "CLOSED_WON"
    CLOSED_LOST = "CLOSED_LOST"


@dataclass
class Deal(DomainEntity):
    lead_id: Optional[str] = None
    company_id: Optional[str] = None
    owner: Optional[str] = None
    value: float = 0.0
    currency: str = "USD"
    probability: float = 0.0     # 0.0–1.0
    expected_close_date: Optional[date] = None

    activities: list[dict[str, Any]] = field(default_factory=list)
    stakeholders: list[str] = field(default_factory=list)  # contact ids
    risks: list[dict[str, Any]] = field(default_factory=list)
    notes: list[dict[str, Any]] = field(default_factory=list)

    @property
    def stage(self) -> str:
        return self.status
