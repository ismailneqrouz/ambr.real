"""Shared test fixtures and helpers.

These tests target the kernel and SDK directly (no HTTP layer), which is the
right altitude for the security-critical guarantees: isolation, permissions, and
session separation are properties of the kernel, not the transport.
"""

from __future__ import annotations

from dataclasses import dataclass

import pytest

from backend.bootstrap import Kernel, build_kernel
from backend.core.config import Settings
from backend.core.context import Actor, RequestContext
from backend.core.ids import new_request_id


@dataclass
class TenantHandle:
    """Everything a test needs to act as a provisioned tenant's owner."""

    tenant_id: str
    org_id: str
    workspace_id: str
    owner_id: str
    owner_email: str
    owner_password: str
    ctx: RequestContext  # workspace-scoped, owner permissions


@pytest.fixture()
def kernel() -> Kernel:
    # Force in-memory adapters regardless of ambient env.
    return build_kernel(Settings(storage_mode="memory", event_bus_mode="memory"))


def provision(kernel: Kernel, *, slug: str, name: str | None = None) -> TenantHandle:
    name = name or slug.title()
    base = RequestContext.anonymous(new_request_id())
    tenant, org, ws, owner = kernel.sdk.identity.provision_tenant(
        base,
        name=name,
        slug=slug,
        owner_email=f"owner@{slug}.com",
        owner_name=f"{name} Owner",
        owner_password="password12345",
    )
    ctx = owner_context(kernel, tenant_id=tenant.id, user_id=owner.id, workspace_id=ws.id)
    return TenantHandle(
        tenant_id=tenant.id,
        org_id=org.id,
        workspace_id=ws.id,
        owner_id=owner.id,
        owner_email=owner.email,
        owner_password="password12345",
        ctx=ctx,
    )


def owner_context(
    kernel: Kernel, *, tenant_id: str, user_id: str, workspace_id: str
) -> RequestContext:
    """Build a fully-populated, workspace-scoped context for a user."""
    lookup = RequestContext.anonymous(new_request_id()).with_actor(
        Actor(id="system", type="service"), tenant_id=tenant_id
    )
    user = kernel.sdk.identity.get_user(lookup, user_id)
    perms = kernel.services.permissions.resolve_permissions(user)
    actor = Actor(id=user.id, type="user", email=user.email, display_name=user.name)
    return (
        RequestContext.anonymous(new_request_id())
        .with_actor(actor, tenant_id=tenant_id, organization_id=user.organization_id, permissions=perms)
        .with_workspace(workspace_id)
    )
