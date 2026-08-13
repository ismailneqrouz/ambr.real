"""Authentication service.

Verifies credentials and issues access tokens. Authentication proves *who* the
actor is; it does not decide *what* they can do (that is the PermissionService).
The token carries only identity claims; permissions are resolved fresh on every
request so revocations take effect immediately.
"""

from __future__ import annotations

from backend.core.context import Actor, RequestContext
from backend.core.errors import AuthenticationError
from backend.models import User, UserStatus
from backend.security.passwords import verify_password
from backend.security.tokens import decode_token, issue_token
from backend.services.identity_service import IdentityService
from backend.services.permission_service import PermissionService


class AuthService:
    def __init__(
        self,
        *,
        identity: IdentityService,
        permissions: PermissionService,
    ) -> None:
        self._identity = identity
        self._permissions = permissions

    def authenticate(self, *, tenant_id: str, email: str, password: str) -> tuple[User, str]:
        """Verify credentials for a tenant and return (user, access_token)."""
        user = self._identity.find_user_by_email(email, tenant_id)
        # Constant-ish behaviour: same error whether user missing or bad password.
        if not user or not user.password_hash or not verify_password(password, user.password_hash):
            raise AuthenticationError("invalid email or password")
        if user.status != UserStatus.ACTIVE:
            raise AuthenticationError("user account is not active")

        token = issue_token(
            subject=user.id,
            tenant_id=tenant_id,
            organization_id=user.organization_id,
        )
        return user, token

    def build_context_from_token(self, request_id: str, token: str) -> RequestContext:
        """Rebuild a fully-populated RequestContext from a bearer token.

        Resolves the user and expands their permissions fresh. Called by the
        authentication middleware on every request.
        """
        claims = decode_token(token)
        tenant_id = claims["tenant_id"]
        user_id = claims["sub"]

        # Look up the user within their tenant to resolve current roles.
        from backend.core.context import RequestContext as _Ctx

        lookup_ctx = _Ctx.anonymous(request_id).with_actor(
            Actor(id="system", type="service"), tenant_id=tenant_id
        )
        user = self._identity.get_user(lookup_ctx, user_id)

        permissions = self._permissions.resolve_permissions(user)
        actor = Actor(id=user.id, type="user", email=user.email, display_name=user.name)
        return (
            _Ctx.anonymous(request_id)
            .with_actor(
                actor,
                tenant_id=tenant_id,
                organization_id=user.organization_id,
                permissions=permissions,
            )
        )
