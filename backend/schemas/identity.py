"""Identity & auth wire schemas."""

from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, EmailStr, Field


class LoginRequest(BaseModel):
    tenant_slug: str
    email: EmailStr
    password: str = Field(min_length=1)


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user_id: str
    tenant_id: str


class LoginResult(BaseModel):
    """Login outcome: either an access token, or a 2FA challenge to complete."""
    access_token: Optional[str] = None
    token_type: str = "bearer"
    user_id: Optional[str] = None
    tenant_id: Optional[str] = None
    mfa_required: bool = False
    mfa_token: Optional[str] = None


class TotpSetupResponse(BaseModel):
    secret: str
    otpauth_uri: str


class TotpCodeRequest(BaseModel):
    code: str = Field(min_length=6, max_length=8)


class TotpLoginRequest(BaseModel):
    mfa_token: str
    code: str = Field(min_length=6, max_length=8)


class TotpStatus(BaseModel):
    enabled: bool


class ProvisionTenantRequest(BaseModel):
    name: str
    slug: str = Field(pattern=r"^[a-z0-9][a-z0-9-]{1,62}$")
    owner_email: EmailStr
    owner_name: str
    owner_password: str = Field(min_length=8)


class UserOut(BaseModel):
    id: str
    email: str
    name: str
    status: str
    organization_id: Optional[str]
    workspace_ids: list[str]
    role_ids: list[str]


class CreateUserRequest(BaseModel):
    email: EmailStr
    name: str
    role_names: list[str]
    workspace_ids: list[str]
    password: Optional[str] = None


class AssignRolesRequest(BaseModel):
    role_names: list[str]


class WorkspaceOut(BaseModel):
    id: str
    name: str
    slug: str
    organization_id: Optional[str]


class CreateWorkspaceRequest(BaseModel):
    name: str
    slug: str


class RoleOut(BaseModel):
    id: str
    name: str
    description: str
    permissions: list[str]
    is_system: bool


class MeResponse(BaseModel):
    user: UserOut
    tenant_id: str
    permissions: list[str]
    workspaces: list[WorkspaceOut]
