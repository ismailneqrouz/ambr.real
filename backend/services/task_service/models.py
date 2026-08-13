"""Task model + lifecycle states.

A task can relate to any domain object (lead, deal, campaign, client) or an
external agent execution, via a generic (`related_type`, `related_id`) reference.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Optional

from backend.domain.base_entity import DomainEntity


class TaskStatus:
    TODO = "TODO"
    IN_PROGRESS = "IN_PROGRESS"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"


class TaskPriority:
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    URGENT = "urgent"


@dataclass
class Task(DomainEntity):
    title: str = ""
    description: str = ""
    owner: Optional[str] = None
    related_type: Optional[str] = None  # "lead" | "deal" | "campaign" | "client" | "agent_execution"
    related_id: Optional[str] = None
    priority: str = TaskPriority.MEDIUM
    deadline: Optional[datetime] = None
