"""Role model — a named bundle of permissions.

Roles are tenant-scoped so customers can define their own. AMBR seeds a set of
system roles (owner, admin, sales_manager, sales_rep, analyst, viewer) per
tenant, but tenants may create custom roles. Permissions are stored as the
stable string keys defined in `backend.security.permissions`.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

from backend.models.base import Entity


@dataclass
class Role(Entity):
    tenant_id: Optional[str] = None
    name: str = ""
    description: str = ""
    permissions: list[str] = field(default_factory=list)
    # System roles are AMBR-managed and cannot be deleted by tenants.
    is_system: bool = False
