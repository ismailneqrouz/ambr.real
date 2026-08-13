"""Identity management endpoints: users, workspaces, roles.

All routes are permission-gated. User/role/workspace management sits at the
tenant level, so these use the authenticated (not workspace-scoped) context and
enforce the corresponding `can_manage_*` permission.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends

from backend.api.dependencies import get_authenticated_context, get_kernel, require_permission
from backend.bootstrap import Kernel
from backend.core.context import RequestContext
from backend.schemas.identity import (
    AssignRolesRequest,
    CreateUserRequest,
    CreateWorkspaceRequest,
    RoleOut,
    UserOut,
    WorkspaceOut,
)
from backend.security.permissions import Permission

router = APIRouter(tags=["identity"])


def _user_out(u) -> UserOut:
    return UserOut(
        id=u.id, email=u.email, name=u.name, status=u.status.value,
        organization_id=u.organization_id, workspace_ids=u.workspace_ids, role_ids=u.role_ids,
    )


@router.get("/users", response_model=list[UserOut])
def list_users(
    ctx: RequestContext = Depends(require_permission(Permission.MANAGE_USERS.value)),
    kernel: Kernel = Depends(get_kernel),
) -> list[UserOut]:
    return [_user_out(u) for u in kernel.sdk.identity.list_users(ctx)]


@router.post("/users", response_model=UserOut, status_code=201)
def create_user(
    body: CreateUserRequest,
    ctx: RequestContext = Depends(require_permission(Permission.MANAGE_USERS.value)),
    kernel: Kernel = Depends(get_kernel),
) -> UserOut:
    user = kernel.sdk.identity.create_user(
        ctx,
        email=body.email,
        name=body.name,
        role_names=body.role_names,
        workspace_ids=body.workspace_ids,
        password=body.password,
    )
    return _user_out(user)


@router.put("/users/{user_id}/roles", response_model=UserOut)
def assign_roles(
    user_id: str,
    body: AssignRolesRequest,
    ctx: RequestContext = Depends(require_permission(Permission.MANAGE_ROLES.value)),
    kernel: Kernel = Depends(get_kernel),
) -> UserOut:
    user = kernel.sdk.identity.assign_roles(ctx, user_id, body.role_names)
    return _user_out(user)


@router.get("/roles", response_model=list[RoleOut])
def list_roles(
    ctx: RequestContext = Depends(get_authenticated_context),
    kernel: Kernel = Depends(get_kernel),
) -> list[RoleOut]:
    return [
        RoleOut(
            id=r.id, name=r.name, description=r.description,
            permissions=r.permissions, is_system=r.is_system,
        )
        for r in kernel.sdk.identity.list_roles(ctx)
    ]


@router.get("/workspaces", response_model=list[WorkspaceOut])
def list_workspaces(
    ctx: RequestContext = Depends(get_authenticated_context),
    kernel: Kernel = Depends(get_kernel),
) -> list[WorkspaceOut]:
    user = kernel.sdk.identity.get_user(ctx, ctx.require_actor().id)
    return [
        WorkspaceOut(id=w.id, name=w.name, slug=w.slug, organization_id=w.organization_id)
        for w in kernel.sdk.identity.list_workspaces_for_user(ctx, user)
    ]


@router.post("/workspaces", response_model=WorkspaceOut, status_code=201)
def create_workspace(
    body: CreateWorkspaceRequest,
    ctx: RequestContext = Depends(require_permission(Permission.MANAGE_WORKSPACES.value)),
    kernel: Kernel = Depends(get_kernel),
) -> WorkspaceOut:
    ws = kernel.sdk.identity.create_workspace(ctx, name=body.name, slug=body.slug)
    return WorkspaceOut(id=ws.id, name=ws.name, slug=ws.slug, organization_id=ws.organization_id)
