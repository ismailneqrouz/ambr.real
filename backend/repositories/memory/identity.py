"""In-memory identity repositories: tenant, org, workspace, user, role, team.

Users/roles/orgs/workspaces are tenant-scoped but NOT workspace-scoped (they
exist above the workspace level), so those repositories set
`workspace_scoped = False`. Leads/sessions/campaigns are workspace-scoped.
"""

from __future__ import annotations

from typing import Optional

from backend.models import Organization, Role, Team, Tenant, User, Workspace
from backend.repositories.base import (
    Repository,
    TenantScopedRepository,
)


class InMemoryTenantRepository(Repository[Tenant]):
    collection_name = "tenants"

    def get_by_slug(self, slug: str) -> Optional[Tenant]:
        with self._store.lock:
            for entity in self._collection().values():
                if getattr(entity, "slug", None) == slug:
                    return self.get(entity.id)
        return None


class InMemoryOrganizationRepository(TenantScopedRepository[Organization]):
    collection_name = "organizations"
    workspace_scoped = False


class InMemoryWorkspaceRepository(TenantScopedRepository[Workspace]):
    collection_name = "workspaces"
    workspace_scoped = False


class InMemoryUserRepository(TenantScopedRepository[User]):
    collection_name = "users"
    workspace_scoped = False

    def find_by_email(self, email: str, tenant_id: str) -> Optional[User]:
        """Email lookup is tenant-scoped: the same email in two tenants is two users."""
        normalized = email.strip().lower()
        with self._store.lock:
            for entity in self._collection().values():
                user: User = entity  # type: ignore[assignment]
                if user.tenant_id == tenant_id and user.email.strip().lower() == normalized:
                    return self.get(user.id)  # type: ignore[return-value]
        return None

    def get(self, entity_id: str) -> Optional[User]:  # convenience for auth flow
        import copy

        with self._store.lock:
            found = self._collection().get(entity_id)
            return copy.deepcopy(found) if found else None  # type: ignore[return-value]


class InMemoryRoleRepository(TenantScopedRepository[Role]):
    collection_name = "roles"
    workspace_scoped = False

    def find_by_name(self, name: str, tenant_id: str) -> Optional[Role]:
        with self._store.lock:
            for entity in self._collection().values():
                role: Role = entity  # type: ignore[assignment]
                if role.tenant_id == tenant_id and role.name == name:
                    return self.get(role.id)  # type: ignore[return-value]
        return None

    def get(self, entity_id: str) -> Optional[Role]:
        import copy

        with self._store.lock:
            found = self._collection().get(entity_id)
            return copy.deepcopy(found) if found else None  # type: ignore[return-value]


class InMemoryTeamRepository(TenantScopedRepository[Team]):
    collection_name = "teams"
    workspace_scoped = True
