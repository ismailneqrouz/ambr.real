"""User model — a person (or the record of one) within a tenant.

A user is tenant-scoped: identities never span tenants. The same human at two
customer companies is two distinct User records. `workspace_ids` lists the
workspaces the user may enter; `role_ids` map to Role records that resolve into
concrete permissions.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional

from backend.models.base import Entity


class UserStatus(str, Enum):
    ACTIVE = "active"
    INVITED = "invited"
    SUSPENDED = "suspended"
    DEACTIVATED = "deactivated"


@dataclass
class User(Entity):
    tenant_id: Optional[str] = None
    organization_id: Optional[str] = None
    email: str = ""
    name: str = ""
    status: UserStatus = UserStatus.INVITED
    workspace_ids: list[str] = field(default_factory=list)
    role_ids: list[str] = field(default_factory=list)
    # Hashed credential material only — never a plaintext password. Auth is
    # verified in the security layer; the model just stores the hash.
    password_hash: Optional[str] = None
    # 2-step verification (TOTP). `totp_secret` is provisioned at setup; 2FA is
    # only enforced once `totp_enabled` is True (verified with a first code).
    totp_secret: Optional[str] = None
    totp_enabled: bool = False
