"""Company model + lifecycle states."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Optional


class CompanyStatus:
    NEW = "NEW"
    ENRICHED = "ENRICHED"
    ACTIVE = "ACTIVE"
    ARCHIVED = "ARCHIVED"


from backend.domain.base_entity import DomainEntity  # noqa: E402


@dataclass
class Company(DomainEntity):
    name: str = ""
    domain: str = ""            # web domain, e.g. "acme.com"
    industry: str = ""
    size: str = ""              # e.g. "51-200"
    country: str = ""
    location: str = ""
    revenue_range: str = ""
    employees: Optional[int] = None
    website: str = ""
    description: str = ""

    # --- intelligence fields (populated by enrichment / future AI) -----------
    company_profile: dict[str, Any] = field(default_factory=dict)
    market_segment: str = ""
    technology_stack: list[str] = field(default_factory=list)
    business_model: str = ""
    growth_stage: str = ""       # e.g. "seed", "growth", "mature"
