"""Identity service — tenants, organizations, workspaces, users, teams, roles.

This service owns the lifecycle of the tenancy graph. Tenant provisioning seeds
the canonical system roles so a brand-new tenant is immediately usable. All
mutations emit events and (for sensitive ones) audit records.

Note the isolation discipline: every method that touches tenant-scoped data
takes a RequestContext and lets the repository enforce scope. The only methods
that operate above a tenant context are `create_tenant` and the bootstrap of the
first owner — the genuinely tenant-establishing operations.
"""

from __future__ import annotations

from typing import Optional

from backend.core.context import Actor, RequestContext
from backend.core.errors import ConflictError, NotFoundError, ValidationError
from backend.core.ids import new_id
from backend.events.types import EventType
from backend.models import (
    Organization,
    Role,
    Team,
    Tenant,
    TenantStatus,
    User,
    UserStatus,
    Workspace,
)
from backend.security.passwords import hash_password
from backend.security.permissions import SYSTEM_ROLES
from backend.repositories.memory.identity import (
    InMemoryOrganizationRepository,
    InMemoryRoleRepository,
    InMemoryTeamRepository,
    InMemoryTenantRepository,
    InMemoryUserRepository,
    InMemoryWorkspaceRepository,
)
from backend.services.audit_service import AuditService
from backend.services.event_service import EventService


class IdentityService:
    def __init__(
        self,
        *,
        tenants: InMemoryTenantRepository,
        organizations: InMemoryOrganizationRepository,
        workspaces: InMemoryWorkspaceRepository,
        users: InMemoryUserRepository,
        roles: InMemoryRoleRepository,
        teams: InMemoryTeamRepository,
        events: EventService,
        audit: AuditService,
    ) -> None:
        self._tenants = tenants
        self._organizations = organizations
        self._workspaces = workspaces
        self._users = users
        self._roles = roles
        self._teams = teams
        self._events = events
        self._audit = audit

    # --- tenant provisioning --------------------------------------------------

    def provision_tenant(
        self,
        ctx: RequestContext,
        *,
        name: str,
        slug: str,
        owner_email: str,
        owner_name: str,
        owner_password: str,
    ) -> tuple[Tenant, Organization, Workspace, User]:
        """Create a tenant with its first org, workspace, system roles, and owner.

        This is the one bootstrap flow that legitimately runs without a tenant on
        the incoming context; it *establishes* the tenant. Everything it creates
        is then stamped with the new tenant id via a derived context.
        """
        if self._tenants.get_by_slug(slug):
            raise ConflictError(f"tenant slug '{slug}' is already taken")

        tenant = self._tenants.add(
            Tenant(id=new_id("tenant"), name=name, slug=slug, status=TenantStatus.TRIAL)
        )

        # Derive a context scoped to the freshly created tenant for all
        # subsequent writes, so repository isolation checks pass.
        tctx = ctx.with_actor(
            Actor(id="system", type="service", display_name="provisioning"),
            tenant_id=tenant.id,
        )

        org = self._organizations.create(
            Organization(id=new_id("org"), name=name), tctx
        )
        octx = tctx.with_workspace("").with_actor(  # org known now
            Actor(id="system", type="service"), tenant_id=tenant.id, organization_id=org.id
        )

        workspace = self._workspaces.create(
            Workspace(id=new_id("ws"), name="Default", slug="default", organization_id=org.id),
            octx,
        )

        seeded_roles = self._seed_system_roles(octx, tenant.id)
        owner_role = seeded_roles["owner"]

        owner = self._users.create(
            User(
                id=new_id("user"),
                organization_id=org.id,
                email=owner_email,
                name=owner_name,
                status=UserStatus.ACTIVE,
                workspace_ids=[workspace.id],
                role_ids=[owner_role.id],
                password_hash=hash_password(owner_password),
            ),
            octx,
        )

        self._events.publish(tctx, EventType.TENANT_CREATED.value, {"tenant_id": tenant.id})
        self._events.publish(octx, EventType.WORKSPACE_CREATED.value, {"workspace_id": workspace.id})
        self._events.publish(octx, EventType.USER_CREATED.value, {"user_id": owner.id})
        return tenant, org, workspace, owner

    def get_tenant_by_slug(self, slug: str) -> Optional[Tenant]:
        """Resolve a tenant by its public slug (used by the login flow)."""
        return self._tenants.get_by_slug(slug)

    def _seed_system_roles(self, ctx: RequestContext, tenant_id: str) -> dict[str, Role]:
        seeded: dict[str, Role] = {}
        for name, spec in SYSTEM_ROLES.items():
            role = self._roles.create(
                Role(
                    id=new_id("role"),
                    name=name,
                    description=spec["description"],
                    permissions=list(spec["permissions"]),
                    is_system=True,
                ),
                ctx,
            )
            seeded[name] = role
        return seeded

    # --- users ----------------------------------------------------------------

    def create_user(
        self,
        ctx: RequestContext,
        *,
        email: str,
        name: str,
        role_names: list[str],
        workspace_ids: list[str],
        password: Optional[str] = None,
    ) -> User:
        tenant = ctx.require_tenant()
        if self._users.find_by_email(email, tenant):
            raise ConflictError(f"a user with email '{email}' already exists in this tenant")

        role_ids: list[str] = []
        for role_name in role_names:
            role = self._roles.find_by_name(role_name, tenant)
            if not role:
                raise ValidationError(f"unknown role '{role_name}'")
            role_ids.append(role.id)

        user = self._users.create(
            User(
                id=new_id("user"),
                organization_id=ctx.organization_id,
                email=email,
                name=name,
                status=UserStatus.INVITED,
                workspace_ids=workspace_ids,
                role_ids=role_ids,
                password_hash=hash_password(password) if password else None,
            ),
            ctx,
        )
        self._audit.record(
            ctx, action="user.created", target_type="user", target_id=user.id,
            new_value={"email": email, "roles": role_names},
        )
        self._events.publish(ctx, EventType.USER_CREATED.value, {"user_id": user.id})
        return user

    def get_user(self, ctx: RequestContext, user_id: str) -> User:
        user = self._users.find_by_id(user_id, ctx)
        if not user:
            raise NotFoundError(f"user {user_id} not found")
        return user

    def save_user(self, ctx: RequestContext, user: User) -> User:
        """Persist changes to an existing user (scope-checked by the repository)."""
        self._users.save(user, ctx)
        return user

    def find_user_by_email(self, email: str, tenant_id: str) -> Optional[User]:
        return self._users.find_by_email(email, tenant_id)

    def list_users(self, ctx: RequestContext) -> list[User]:
        return self._users.list(ctx)

    def assign_roles(self, ctx: RequestContext, user_id: str, role_names: list[str]) -> User:
        tenant = ctx.require_tenant()
        user = self.get_user(ctx, user_id)
        old_roles = list(user.role_ids)
        role_ids: list[str] = []
        for role_name in role_names:
            role = self._roles.find_by_name(role_name, tenant)
            if not role:
                raise ValidationError(f"unknown role '{role_name}'")
            role_ids.append(role.id)
        user.role_ids = role_ids
        self._users.save(user, ctx)
        self._audit.record(
            ctx, action="permission.changed", target_type="user", target_id=user.id,
            old_value=old_roles, new_value=role_ids, reason="role assignment",
        )
        self._events.publish(ctx, EventType.PERMISSION_CHANGED.value, {"user_id": user.id})
        return user

    # --- workspaces / orgs ----------------------------------------------------

    def create_workspace(self, ctx: RequestContext, *, name: str, slug: str) -> Workspace:
        workspace = self._workspaces.create(
            Workspace(id=new_id("ws"), name=name, slug=slug, organization_id=ctx.organization_id),
            ctx,
        )
        self._events.publish(ctx, EventType.WORKSPACE_CREATED.value, {"workspace_id": workspace.id})
        return workspace

    def list_workspaces_for_user(self, ctx: RequestContext, user: User) -> list[Workspace]:
        """Return only the workspaces the user is a member of, within the tenant."""
        return [
            ws
            for ws in self._workspaces.list(ctx)
            if ws.id in set(user.workspace_ids)
        ]

    def get_workspace(self, ctx: RequestContext, workspace_id: str) -> Workspace:
        ws = self._workspaces.find_by_id(workspace_id, ctx)
        if not ws:
            raise NotFoundError(f"workspace {workspace_id} not found")
        return ws

    def list_organizations(self, ctx: RequestContext) -> list[Organization]:
        return self._organizations.list(ctx)

    # --- roles / teams --------------------------------------------------------

    def list_roles(self, ctx: RequestContext) -> list[Role]:
        return self._roles.list(ctx)

    def create_role(
        self, ctx: RequestContext, *, name: str, permissions: list[str], description: str = ""
    ) -> Role:
        tenant = ctx.require_tenant()
        if self._roles.find_by_name(name, tenant):
            raise ConflictError(f"role '{name}' already exists")
        role = self._roles.create(
            Role(id=new_id("role"), name=name, description=description, permissions=permissions),
            ctx,
        )
        self._events.publish(ctx, EventType.ROLE_CREATED.value, {"role_id": role.id})
        return role

    def create_team(self, ctx: RequestContext, *, name: str, member_user_ids: list[str]) -> Team:
        return self._teams.create(
            Team(id=new_id("team"), name=name, member_user_ids=member_user_ids), ctx
        )
