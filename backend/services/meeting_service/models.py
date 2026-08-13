"""Meeting model + lifecycle states.

`transcription_reference` is a *pointer* (object-storage key) to a transcript, not
the transcript itself — the actual media lives behind the Object Storage
abstraction. Outcomes and follow-up tasks are structured so the future AI layer
can act on them.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Optional

from backend.domain.base_entity import DomainEntity


class MeetingStatus:
    SCHEDULED = "SCHEDULED"
    STARTED = "STARTED"
    COMPLETED = "COMPLETED"
    CANCELLED = "CANCELLED"


@dataclass
class Meeting(DomainEntity):
    title: str = ""
    participants: list[str] = field(default_factory=list)  # user + contact ids
    company_id: Optional[str] = None
    lead_id: Optional[str] = None
    deal_id: Optional[str] = None
    scheduled_at: Optional[datetime] = None
    duration_minutes: int = 30

    notes: str = ""
    transcription_reference: Optional[str] = None  # object-storage key
    outcomes: list[dict[str, Any]] = field(default_factory=list)
    follow_up_task_ids: list[str] = field(default_factory=list)
