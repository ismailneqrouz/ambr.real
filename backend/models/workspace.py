"""Workspace model — an operational environment inside a tenant.

Workspaces are the day-to-day boundary: leads, campaigns, agents, and memories
all live inside exactly one workspace. A user may belong to several workspaces
but always operates within one at a time (the active workspace on their context).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Optional

from backend.models.base import Entity


@dataclass
class Workspace(Entity):
    tenant_id: Optional[str] = None
    organization_id: Optional[str] = None
    name: str = ""
    slug: str = ""
    settings: dict[str, Any] = field(default_factory=dict)
