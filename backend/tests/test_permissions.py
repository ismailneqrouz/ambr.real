"""Permission validation — RBAC grants and denials, plus the ABAC visibility seam."""

from __future__ import annotations

import pytest

from backend.core.errors import AuthorizationError
from backend.models import Team
from backend.models.base import Visibility
from backend.security.permissions import Permission
from backend.tests.conftest import provision


def test_owner_has_full_permissions(kernel):
    acme = provision(kernel, slug="acme")
    for perm in Permission:
        assert kernel.sdk.permissions.check(acme.ctx, perm.value)


def test_viewer_is_denied_write_actions(kernel):
    acme = provision(kernel, slug="acme")
    # Create a viewer user and derive their context.
    viewer = kernel.sdk.identity.create_user(
        acme.ctx, email="viewer@acme.com", name="View Only",
        role_names=["viewer"], workspace_ids=[acme.workspace_id], password="password12345",
    )
    from backend.tests.conftest import owner_context

    vctx = owner_context(kernel, tenant_id=acme.tenant_id, user_id=viewer.id, workspace_id=acme.workspace_id)

    assert kernel.sdk.permissions.check(vctx, Permission.VIEW_LEADS.value)
    assert not kernel.sdk.permissions.check(vctx, Permission.EXECUTE_AGENTS.value)
    with pytest.raises(AuthorizationError):
        kernel.sdk.permissions.require(vctx, Permission.LAUNCH_CAMPAIGNS.value)


def test_abac_private_visibility_restricts_to_creator(kernel):
    acme = provision(kernel, slug="acme")
    # A private resource created by the owner.
    resource = Team(id="team_x", name="secret", tenant_id=acme.tenant_id,
                    workspace_id=acme.workspace_id, created_by=acme.owner_id,
                    visibility=Visibility.PRIVATE)

    # Owner (creator) passes the ABAC narrowing.
    assert kernel.sdk.permissions.check(acme.ctx, Permission.VIEW_LEADS.value, resource=resource)

    # A different user with the same RBAC permission is narrowed out by PRIVATE.
    other = kernel.sdk.identity.create_user(
        acme.ctx, email="rep@acme.com", name="Rep",
        role_names=["sales_rep"], workspace_ids=[acme.workspace_id], password="password12345",
    )
    from backend.tests.conftest import owner_context

    octx = owner_context(kernel, tenant_id=acme.tenant_id, user_id=other.id, workspace_id=acme.workspace_id)
    assert kernel.sdk.permissions.check(octx, Permission.VIEW_LEADS.value)  # has RBAC grant
    assert not kernel.sdk.permissions.check(octx, Permission.VIEW_LEADS.value, resource=resource)
