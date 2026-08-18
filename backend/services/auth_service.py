"""Authentication service.

Verifies credentials and issues access tokens. Authentication proves *who* the
actor is; it does not decide *what* they can do (that is the PermissionService).
The token carries only identity claims; permissions are resolved fresh on every
request so revocations take effect immediately.
"""

from __future__ import annotations

from backend.core.context import Actor, RequestContext
from backend.core.errors import AuthenticationError
from backend.core.ids import new_request_id
from backend.models import User, UserStatus
from backend.security.passwords import verify_password
from backend.security.tokens import decode_token, issue_token
from backend.security.totp import generate_secret, otpauth_uri, verify_totp
from backend.services.identity_service import IdentityService
from backend.services.permission_service import PermissionService

# The MFA challenge (returned when a 2FA-enabled user passes password) is a
# short-lived token; the user has this long to submit their authenticator code.
_MFA_CHALLENGE_TTL = 300


class AuthService:
    def __init__(
        self,
        *,
        identity: IdentityService,
        permissions: PermissionService,
    ) -> None:
        self._identity = identity
        self._permissions = permissions

    # --- credentials & tokens -------------------------------------------------

    def verify_credentials(self, *, tenant_id: str, email: str, password: str) -> User:
        """Verify email + password for a tenant; return the user (no token)."""
        user = self._identity.find_user_by_email(email, tenant_id)
        # Constant-ish behaviour: same error whether user missing or bad password.
        if not user or not user.password_hash or not verify_password(password, user.password_hash):
            raise AuthenticationError("invalid email or password")
        if user.status != UserStatus.ACTIVE:
            raise AuthenticationError("user account is not active")
        return user

    def issue_access_token(self, user: User, tenant_id: str) -> str:
        return issue_token(subject=user.id, tenant_id=tenant_id, organization_id=user.organization_id)

    def authenticate(self, *, tenant_id: str, email: str, password: str) -> tuple[User, str]:
        """Verify credentials and return (user, access_token). (No 2FA gate — used
        by the provision flow and tests; the login router applies the 2FA gate.)"""
        user = self.verify_credentials(tenant_id=tenant_id, email=email, password=password)
        return user, self.issue_access_token(user, tenant_id)

    # --- 2-step verification (TOTP) ------------------------------------------

    def _lookup_ctx(self, tenant_id: str) -> RequestContext:
        return RequestContext.anonymous(new_request_id()).with_actor(
            Actor(id="system", type="service"), tenant_id=tenant_id
        )

    def setup_totp(self, ctx: RequestContext, user_id: str) -> tuple[str, str]:
        """Provision a TOTP secret (not yet enabled). Returns (secret, otpauth_uri)."""
        user = self._identity.get_user(ctx, user_id)
        secret = generate_secret()
        user.totp_secret = secret
        user.totp_enabled = False
        self._identity.save_user(ctx, user)
        return secret, otpauth_uri(secret, account=user.email)

    def enable_totp(self, ctx: RequestContext, user_id: str, code: str) -> bool:
        """Enable 2FA once the user proves a valid code from their app."""
        user = self._identity.get_user(ctx, user_id)
        if not user.totp_secret or not verify_totp(user.totp_secret, code):
            return False
        user.totp_enabled = True
        self._identity.save_user(ctx, user)
        return True

    def disable_totp(self, ctx: RequestContext, user_id: str, code: str) -> bool:
        user = self._identity.get_user(ctx, user_id)
        if not user.totp_enabled or not user.totp_secret or not verify_totp(user.totp_secret, code):
            return False
        user.totp_enabled = False
        user.totp_secret = None
        self._identity.save_user(ctx, user)
        return True

    def issue_mfa_challenge(self, user: User, tenant_id: str) -> str:
        return issue_token(
            subject=user.id, tenant_id=tenant_id, organization_id=user.organization_id,
            extra={"mfa_pending": True}, ttl_seconds=_MFA_CHALLENGE_TTL,
        )

    def complete_mfa_login(self, mfa_token: str, code: str) -> tuple[User, str]:
        """Second login step: validate the challenge + TOTP code → access token."""
        claims = decode_token(mfa_token)  # raises on expiry/tamper
        if not claims.get("mfa_pending"):
            raise AuthenticationError("invalid MFA challenge")
        tenant_id, user_id = claims["tenant_id"], claims["sub"]
        user = self._identity.get_user(self._lookup_ctx(tenant_id), user_id)
        if not user.totp_enabled or not user.totp_secret or not verify_totp(user.totp_secret, code):
            raise AuthenticationError("invalid or expired code")
        return user, self.issue_access_token(user, tenant_id)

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
