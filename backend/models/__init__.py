"""Domain models.

Pure data + invariants. Models know nothing about storage, HTTP, or transport.
Every tenant-scoped entity inherits from `TenantScopedEntity`, which is what the
repository layer keys its automatic isolation filtering on.
"""

from backend.models.base import Entity, TenantScopedEntity, Visibility
from backend.models.tenant import Tenant, TenantStatus
from backend.models.organization import Organization
from backend.models.workspace import Workspace
from backend.models.user import User, UserStatus
from backend.models.team import Team
from backend.models.role import Role
from backend.models.session import Session, SessionStatus
from backend.models.event import Event
from backend.models.audit import AuditRecord

__all__ = [
    "Entity",
    "TenantScopedEntity",
    "Visibility",
    "Tenant",
    "TenantStatus",
    "Organization",
    "Workspace",
    "User",
    "UserStatus",
    "Team",
    "Role",
    "Session",
    "SessionStatus",
    "Event",
    "AuditRecord",
]
