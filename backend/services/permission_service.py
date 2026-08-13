"""Permission service — the runtime authorization decision point.

RBAC today, with the ABAC seam already in place. `resolve_permissions` expands a
user's roles into a flat permission set; `check`/`require` enforce it. The
`_evaluate_abac` hook is where attribute rules (visibility bands, ownership, team
membership, per-object overrides) will plug in — it currently short-circuits to
the RBAC result but is called on every check so future rules apply everywhere at
once.
"""

from __future__ import annotations

from typing import Optional

from backend.core.context import RequestContext
from backend.core.errors import AuthorizationError
from backend.models import Role, User
from backend.models.base import TenantScopedEntity, Visibility
from backend.repositories.memory.identity import InMemoryRoleRepository


class PermissionService:
    def __init__(self, role_repository: InMemoryRoleRepository) -> None:
        self._roles = role_repository

    # --- resolution -----------------------------------------------------------

    def resolve_permissions(self, user: User) -> frozenset[str]:
        """Flatten a user's assigned roles into their effective permission set."""
        permissions: set[str] = set()
        for role_id in user.role_ids:
            role: Optional[Role] = self._roles.get(role_id)
            if role and role.tenant_id == user.tenant_id:
                permissions.update(role.permissions)
        return frozenset(permissions)

    # --- checks ---------------------------------------------------------------

    def check(
        self,
        ctx: RequestContext,
        permission: str,
        *,
        resource: Optional[TenantScopedEntity] = None,
    ) -> bool:
        """Return True if the context's actor may perform `permission`.

        RBAC first (fast path), then the ABAC hook for resource-scoped rules.
        """
        if not ctx.has_permission(permission):
            return False
        if resource is not None:
            return self._evaluate_abac(ctx, permission, resource)
        return True

    def require(
        self,
        ctx: RequestContext,
        permission: str,
        *,
        resource: Optional[TenantScopedEntity] = None,
    ) -> None:
        """Raise AuthorizationError unless the check passes."""
        if not self.check(ctx, permission, resource=resource):
            raise AuthorizationError(
                "permission denied",
                details={"required_permission": permission},
            )

    # --- ABAC seam ------------------------------------------------------------

    def _evaluate_abac(
        self, ctx: RequestContext, permission: str, resource: TenantScopedEntity
    ) -> bool:
        """Attribute-based narrowing on top of a granted RBAC permission.

        Implemented now: visibility bands. A PRIVATE resource is only accessible
        to its creator even when the actor holds the RBAC permission. Everything
        else falls through to allow. Future attribute rules (team ownership,
        per-object permission overrides in `resource.permissions`) attach here.
        """
        actor = ctx.actor
        if resource.visibility == Visibility.PRIVATE:
            return bool(actor and resource.created_by == actor.id)
        # WORKSPACE / ORGANIZATION / TENANT bands are already guaranteed by the
        # repository scope + RBAC grant in this phase.
        return True
