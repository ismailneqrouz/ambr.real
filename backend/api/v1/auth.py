"""Authentication endpoints: tenant provisioning and login."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from starlette.requests import Request

from backend.api.dependencies import get_authenticated_context, get_kernel
from backend.bootstrap import Kernel
from backend.core.context import RequestContext
from backend.core.errors import AuthenticationError, NotFoundError
from backend.schemas.identity import (
    LoginRequest,
    LoginResponse,
    LoginResult,
    ProvisionTenantRequest,
    TotpCodeRequest,
    TotpLoginRequest,
    TotpSetupResponse,
    TotpStatus,
)

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/provision", response_model=LoginResponse, status_code=201)
def provision_tenant(
    body: ProvisionTenantRequest, request: Request, kernel: Kernel = Depends(get_kernel)
) -> LoginResponse:
    """Bootstrap a new tenant with its owner. Returns an owner access token.

    In production this is gated behind a signup flow / admin API; exposed here so
    the foundation is usable end-to-end.
    """
    base = request.state.context
    tenant, _org, _ws, owner = kernel.sdk.identity.provision_tenant(
        base,
        name=body.name,
        slug=body.slug,
        owner_email=body.owner_email,
        owner_name=body.owner_name,
        owner_password=body.owner_password,
    )
    _user, token = kernel.sdk.auth.authenticate(
        tenant_id=tenant.id, email=body.owner_email, password=body.owner_password
    )
    return LoginResponse(access_token=token, user_id=owner.id, tenant_id=tenant.id)


@router.post("/login", response_model=LoginResult)
def login(body: LoginRequest, kernel: Kernel = Depends(get_kernel)) -> LoginResult:
    tenant = kernel.sdk.identity.get_tenant_by_slug(body.tenant_slug)
    if not tenant:
        # Same generic failure whether tenant or credentials are wrong.
        raise NotFoundError("invalid tenant or credentials")
    user = kernel.sdk.auth.verify_credentials(
        tenant_id=tenant.id, email=body.email, password=body.password
    )
    # 2FA gate: enabled accounts get a short-lived challenge instead of a token.
    if getattr(user, "totp_enabled", False):
        return LoginResult(
            mfa_required=True,
            mfa_token=kernel.sdk.auth.issue_mfa_challenge(user, tenant.id),
            user_id=user.id,
            tenant_id=tenant.id,
        )
    token = kernel.sdk.auth.issue_access_token(user, tenant.id)
    return LoginResult(access_token=token, user_id=user.id, tenant_id=tenant.id)


@router.post("/2fa/login", response_model=LoginResult)
def two_factor_login(body: TotpLoginRequest, kernel: Kernel = Depends(get_kernel)) -> LoginResult:
    """Second login step: validate the MFA challenge + authenticator code."""
    try:
        user, token = kernel.sdk.auth.complete_mfa_login(body.mfa_token, body.code)
    except Exception as exc:  # noqa: BLE001 - map any failure to a clean 401
        raise AuthenticationError("invalid or expired 2-step code") from exc
    return LoginResult(access_token=token, user_id=user.id, tenant_id=user.tenant_id)


@router.get("/2fa/status", response_model=TotpStatus)
def two_factor_status(
    ctx: RequestContext = Depends(get_authenticated_context), kernel: Kernel = Depends(get_kernel)
) -> TotpStatus:
    user = kernel.sdk.identity.get_user(ctx, ctx.require_actor().id)
    return TotpStatus(enabled=bool(getattr(user, "totp_enabled", False)))


@router.post("/2fa/setup", response_model=TotpSetupResponse)
def two_factor_setup(
    ctx: RequestContext = Depends(get_authenticated_context), kernel: Kernel = Depends(get_kernel)
) -> TotpSetupResponse:
    """Provision a TOTP secret (not yet enforced). Scan the URI, then call enable."""
    secret, uri = kernel.sdk.auth.setup_totp(ctx, ctx.require_actor().id)
    return TotpSetupResponse(secret=secret, otpauth_uri=uri)


@router.post("/2fa/enable", response_model=TotpStatus)
def two_factor_enable(
    body: TotpCodeRequest,
    ctx: RequestContext = Depends(get_authenticated_context),
    kernel: Kernel = Depends(get_kernel),
) -> TotpStatus:
    if not kernel.sdk.auth.enable_totp(ctx, ctx.require_actor().id, body.code):
        raise AuthenticationError("invalid 2-step code")
    return TotpStatus(enabled=True)


@router.post("/2fa/disable", response_model=TotpStatus)
def two_factor_disable(
    body: TotpCodeRequest,
    ctx: RequestContext = Depends(get_authenticated_context),
    kernel: Kernel = Depends(get_kernel),
) -> TotpStatus:
    if not kernel.sdk.auth.disable_totp(ctx, ctx.require_actor().id, body.code):
        raise AuthenticationError("invalid 2-step code")
    return TotpStatus(enabled=False)
