"""In-memory repository adapters (foundation phase).

These are the reference implementations of the repository contracts. They are
production-shaped in behaviour (isolation, scoping, existence-hiding across
tenants) but store data in process memory. Replaced by the `adapters/` package
when real datastores are wired.
"""

from backend.repositories.memory.identity import (
    InMemoryOrganizationRepository,
    InMemoryRoleRepository,
    InMemoryTeamRepository,
    InMemoryTenantRepository,
    InMemoryUserRepository,
    InMemoryWorkspaceRepository,
)
from backend.repositories.memory.platform import (
    InMemoryAuditRepository,
    InMemoryEventRepository,
    InMemorySessionRepository,
)

__all__ = [
    "InMemoryTenantRepository",
    "InMemoryOrganizationRepository",
    "InMemoryWorkspaceRepository",
    "InMemoryUserRepository",
    "InMemoryRoleRepository",
    "InMemoryTeamRepository",
    "InMemorySessionRepository",
    "InMemoryEventRepository",
    "InMemoryAuditRepository",
]
