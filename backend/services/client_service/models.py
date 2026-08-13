"""Client model + lifecycle states."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Optional

from backend.domain.base_entity import DomainEntity


class ClientStatus:
    PROSPECT = "PROSPECT"
    QUALIFIED = "QUALIFIED"
    CUSTOMER = "CUSTOMER"
    ACTIVE = "ACTIVE"
    INACTIVE = "INACTIVE"


@dataclass
class Client(DomainEntity):
    company_id: Optional[str] = None
    name: str = ""
    industry: str = ""
    account_owner: Optional[str] = None  # user id
    preferences: dict[str, Any] = field(default_factory=dict)
    settings: dict[str, Any] = field(default_factory=dict)
    history: list[dict[str, Any]] = field(default_factory=list)
    health_score: float = 0.5  # 0.0–1.0 account health
