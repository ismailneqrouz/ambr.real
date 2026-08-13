"""Current-actor endpoint: identity, permissions, accessible workspaces."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from starlette.requests import Request

from backend.api.dependencies import get_authenticated_context, get_kernel
from backend.bootstrap import Kernel
from backend.core.context import RequestContext
from backend.schemas.identity import MeResponse, UserOut, WorkspaceOut

router = APIRouter(tags=["me"])


@router.get("/me", response_model=MeResponse)
def me(
    request: Request,
    ctx: RequestContext = Depends(get_authenticated_context),
    kernel: Kernel = Depends(get_kernel),
) -> MeResponse:
    user = kernel.sdk.identity.get_user(ctx, ctx.require_actor().id)
    workspaces = kernel.sdk.identity.list_workspaces_for_user(ctx, user)
    return MeResponse(
        user=UserOut(
            id=user.id,
            email=user.email,
            name=user.name,
            status=user.status.value,
            organization_id=user.organization_id,
            workspace_ids=user.workspace_ids,
            role_ids=user.role_ids,
        ),
        tenant_id=ctx.require_tenant(),
        permissions=sorted(ctx.permissions),
        workspaces=[
            WorkspaceOut(id=w.id, name=w.name, slug=w.slug, organization_id=w.organization_id)
            for w in workspaces
        ],
    )
