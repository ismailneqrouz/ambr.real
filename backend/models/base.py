"""Base entity types.

`TenantScopedEntity` is the backbone of AMBR's isolation guarantee. Every object
that can belong to a customer carries `tenant_id` + `workspace_id` and the audit
columns. The repository layer refuses to persist or return any such entity
outside the active context's tenant/workspace.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Optional


class Visibility(str, Enum):
    """Coarse visibility band used by the authorization layer as one ABAC input.

    Fine-grained access is still governed by the permission system; visibility
    is an additional narrowing dimension (e.g. a PRIVATE lead is visible only to
    its creator even to users who hold `can_view_leads`).
    """

    PRIVATE = "private"          # creator only
    WORKSPACE = "workspace"      # any member of the workspace with the permission
    ORGANIZATION = "organization"  # any member of the organization
    TENANT = "tenant"            # anyone in the tenant


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


@dataclass
class Entity:
    """Root of all persisted objects."""

    id: str
    created_at: datetime = field(default_factory=_utcnow)
    updated_at: datetime = field(default_factory=_utcnow)

    def touch(self) -> None:
        self.updated_at = _utcnow()


@dataclass
class TenantScopedEntity(Entity):
    """Any entity owned by a customer. Repositories enforce isolation on these.

    The `tenant_id` and `workspace_id` are non-optional in practice — they are
    typed Optional only so subclasses can use dataclass field ordering, but the
    repository layer rejects writes where either is missing.
    """

    tenant_id: Optional[str] = None
    organization_id: Optional[str] = None
    workspace_id: Optional[str] = None
    created_by: Optional[str] = None
    visibility: Visibility = Visibility.WORKSPACE
    # Per-object permission overrides (ABAC hook). Empty by default; the
    # permission service consults these on top of role-based grants.
    permissions: dict[str, Any] = field(default_factory=dict)
