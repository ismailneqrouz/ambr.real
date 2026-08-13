"""Gateway dependencies: kernel access, authentication, workspace scoping.

These FastAPI dependencies implement the request flow's Authentication and
Authorization stages:

    Bearer token  ->  authenticated RequestContext (identity + permissions)
    X-Workspace-ID header  ->  workspace-scoped context (membership verified)
    require_permission(...) ->  authorization gate for a route

The resulting `RequestContext` is what every handler passes to the SDK.
"""

from __future__ import annotations

from typing import Callable

from starlette.requests import Request

from backend.core.context import RequestContext, set_current_context
from backend.core.errors import AuthenticationError, AuthorizationError, TenantIsolationError
from backend.bootstrap import Kernel


def get_kernel(request: Request) -> Kernel:
    kernel: Kernel = request.app.state.kernel
    return kernel


def _bearer_token(request: Request) -> str:
    header = request.headers.get("Authorization", "")
    if not header.lower().startswith("bearer "):
        raise AuthenticationError("missing bearer token")
    return header.split(" ", 1)[1].strip()


def get_authenticated_context(request: Request) -> RequestContext:
    """Authenticate the request and return an identity-scoped context.

    Does not require a workspace — used by endpoints like /me and workspace
    listing that operate at the tenant level.
    """
    kernel = get_kernel(request)
    base: RequestContext = request.state.context
    token = _bearer_token(request)
    ctx = kernel.sdk.auth.context_from_token(base.request_id, token)
    # Preserve correlation metadata from the base context.
    ctx.metadata.update(base.metadata)
    request.state.context = ctx
    set_current_context(ctx)
    return ctx


def get_workspace_context(request: Request) -> RequestContext:
    """Authenticate AND bind an active workspace from the X-Workspace-ID header.

    Verifies the authenticated user is a member of the requested workspace before
    binding it — this is the point where a forged workspace header is rejected.
    """
    ctx = get_authenticated_context(request)
    workspace_id = request.headers.get("X-Workspace-ID")
    if not workspace_id:
        raise AuthorizationError("X-Workspace-ID header is required for this endpoint")

    kernel = get_kernel(request)
    user = kernel.sdk.identity.get_user(ctx, ctx.require_actor().id)
    if workspace_id not in set(user.workspace_ids):
        # Do not confirm existence of the workspace; treat as an isolation error.
        raise TenantIsolationError("user is not a member of the requested workspace")

    scoped = ctx.with_workspace(workspace_id)
    request.state.context = scoped
    set_current_context(scoped)
    return scoped


def require_permission(permission: str) -> Callable[[Request], RequestContext]:
    """Dependency factory that enforces an RBAC permission on a route."""

    def _dep(request: Request) -> RequestContext:
        # Prefer an already-established workspace context if present.
        ctx: RequestContext = request.state.context
        if not ctx.is_authenticated:
            ctx = get_authenticated_context(request)
        kernel = get_kernel(request)
        kernel.sdk.permissions.require(ctx, permission)
        return ctx

    return _dep
