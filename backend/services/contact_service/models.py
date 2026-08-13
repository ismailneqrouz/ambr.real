"""Contact model + lifecycle states."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

from backend.domain.base_entity import DomainEntity


class ContactStatus:
    UNKNOWN = "UNKNOWN"
    IDENTIFIED = "IDENTIFIED"
    CONNECTED = "CONNECTED"
    ENGAGED = "ENGAGED"
    CUSTOMER = "CUSTOMER"


@dataclass
class Contact(DomainEntity):
    company_id: Optional[str] = None
    name: str = ""
    role: str = ""
    title: str = ""
    email: str = ""
    phone: str = ""
    location: str = ""
    social_profiles: dict[str, str] = field(default_factory=dict)  # {"linkedin": url, ...}

    # --- relationship intelligence ------------------------------------------
    decision_power: str = "unknown"      # e.g. "decision_maker", "influencer", "user"
    influence_level: float = 0.0         # 0.0–1.0
    department: str = ""
    relationship_strength: float = 0.0   # 0.0–1.0
