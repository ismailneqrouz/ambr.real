"""Team model — a named group of users inside a workspace.

Teams are an organizational convenience and a future ABAC input (e.g. "leads
owned by my team"). They carry no permissions of their own in this phase; role
assignment remains at the user level.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

from backend.models.base import TenantScopedEntity


@dataclass
class Team(TenantScopedEntity):
    name: str = ""
    member_user_ids: list[str] = field(default_factory=list)
    lead_user_id: Optional[str] = None
