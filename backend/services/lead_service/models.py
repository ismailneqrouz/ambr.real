"""Lead model + lifecycle states.

The intelligence fields (scores) and the four profile blocks are *placeholders*
that external CrewAI agents will populate later through the Context Service. AMBR
stores and structures them; it does not compute them. They default to empty/zero
and carry their own provenance via the entity metadata.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Optional

from backend.domain.base_entity import DomainEntity


class LeadStatus:
    NEW = "NEW"
    ENRICHED = "ENRICHED"
    QUALIFIED = "QUALIFIED"
    CONTACTED = "CONTACTED"
    ENGAGED = "ENGAGED"
    MEETING = "MEETING"
    PROPOSAL = "PROPOSAL"
    NEGOTIATION = "NEGOTIATION"
    WON = "WON"
    LOST = "LOST"


@dataclass
class Lead(DomainEntity):
    company_id: Optional[str] = None
    contact_id: Optional[str] = None
    source: str = "manual"       # "manual" | "import" | "campaign" | "inbound" | "ai"
    owner: Optional[str] = None  # user id of the owner

    # --- intelligence scores (0.0–1.0; populated later by external agents) ---
    lead_score: float = 0.0
    intent_score: float = 0.0
    fit_score: float = 0.0
    engagement_score: float = 0.0
    priority: str = "medium"     # "low" | "medium" | "high" | "urgent"

    # --- AI profile placeholders (filled by CrewAI via Context Service) ------
    psychology_profile: dict[str, Any] = field(default_factory=dict)
    pain_profile: dict[str, Any] = field(default_factory=dict)
    budget_profile: dict[str, Any] = field(default_factory=dict)
    communication_profile: dict[str, Any] = field(default_factory=dict)
