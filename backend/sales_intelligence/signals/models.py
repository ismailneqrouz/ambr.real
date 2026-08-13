"""Signal model.

Every observation about an entity — from CRM activity to a funding round to a
LinkedIn job post — enters the pipeline as a `Signal` with a common shape: source,
category, confidence, freshness, importance, the related entity, whether it was
AI-generated or human-verified, and a free-form payload. AMBR collects and stores
signals; CrewAI interprets them.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any

from backend.models.base import TenantScopedEntity


class SignalCategory(str, Enum):
    CRM_ACTIVITY = "crm_activity"
    WEBSITE = "website"
    EMAIL = "email"
    MEETING = "meeting"
    CALL = "call"
    LINKEDIN = "linkedin"
    SOCIAL = "social"
    NEWS = "news"
    JOB_POST = "job_post"
    HIRING = "hiring"
    TECHNOLOGY = "technology"
    FUNDING = "funding"
    LEADERSHIP = "leadership_change"
    PRESS = "press"
    PRODUCT_LAUNCH = "product_launch"
    SEARCH = "search"
    REGISTRY = "business_registry"
    FINANCIAL = "financial"
    PATENT = "patent"
    CONFERENCE = "conference"
    PARTNER = "partner_network"
    CUSTOMER_NETWORK = "customer_network"
    CAMPAIGN = "campaign"
    PROPOSAL = "proposal"
    WEBSITE_VISIT = "website_visit"
    INTENT = "intent"
    OTHER = "other"


@dataclass
class Signal(TenantScopedEntity):
    source: str = ""                    # concrete source, e.g. "apollo", "gmail", "crunchbase"
    category: SignalCategory = SignalCategory.OTHER
    subject_type: str = ""              # related entity type
    subject_id: str = ""
    relationship: str = "about"         # how the signal relates to the subject
    title: str = ""
    summary: str = ""
    payload: dict[str, Any] = field(default_factory=dict)
    confidence: float = 0.7
    importance: float = 0.5             # 0.0–1.0 business importance
    signal_time: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    ai_generated: bool = False
    human_verified: bool = False

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id, "source": self.source, "category": self.category.value,
            "subject_type": self.subject_type, "subject_id": self.subject_id,
            "relationship": self.relationship, "title": self.title, "summary": self.summary,
            "payload": self.payload, "confidence": self.confidence, "importance": self.importance,
            "signal_time": self.signal_time.isoformat(), "ai_generated": self.ai_generated,
            "human_verified": self.human_verified, "created_at": self.created_at.isoformat(),
        }
