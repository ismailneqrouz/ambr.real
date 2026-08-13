"""Authentication endpoints: tenant provisioning and login."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from starlette.requests import Request

from backend.api.dependencies import get_kernel
from backend.bootstrap import Kernel
from backend.core.errors import NotFoundError
from backend.schemas.identity import (
    LoginRequest,
    LoginResponse,
    ProvisionTenantRequest,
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


@router.post("/login", response_model=LoginResponse)
def login(body: LoginRequest, kernel: Kernel = Depends(get_kernel)) -> LoginResponse:
    tenant = kernel.sdk.identity.get_tenant_by_slug(body.tenant_slug)
    if not tenant:
        # Same generic failure whether tenant or credentials are wrong.
        raise NotFoundError("invalid tenant or credentials")
    user, token = kernel.sdk.auth.authenticate(
        tenant_id=tenant.id, email=body.email, password=body.password
    )
    return LoginResponse(access_token=token, user_id=user.id, tenant_id=tenant.id)
