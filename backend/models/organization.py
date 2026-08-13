"""Organization model — company structure within a tenant.

A tenant may contain multiple organizations (e.g. subsidiaries, business units).
Organizations sit between the tenant and its workspaces.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Optional

from backend.models.base import Entity


@dataclass
class Organization(Entity):
    tenant_id: Optional[str] = None
    name: str = ""
    # Optional parent for hierarchical org structures (division -> team).
    parent_organization_id: Optional[str] = None
    settings: dict[str, Any] = field(default_factory=dict)
