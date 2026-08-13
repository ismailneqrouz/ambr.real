"""Tenant isolation — the most important guarantee in AMBR.

Data created under one tenant must be structurally invisible and untouchable from
another tenant's context, even when the caller holds every permission.
"""

from __future__ import annotations

import pytest

from backend.core.errors import TenantIsolationError
from backend.models import Team
from backend.core.ids import new_id
from backend.tests.conftest import provision


def test_users_do_not_leak_across_tenants(kernel):
    acme = provision(kernel, slug="acme")
    globex = provision(kernel, slug="globex")

    acme_users = kernel.sdk.identity.list_users(acme.ctx)
    globex_users = kernel.sdk.identity.list_users(globex.ctx)

    acme_ids = {u.id for u in acme_users}
    globex_ids = {u.id for u in globex_users}

    assert acme.owner_id in acme_ids
    assert globex.owner_id in globex_ids
    # No overlap whatsoever.
    assert acme_ids.isdisjoint(globex_ids)
    # Acme cannot see globex's owner.
    assert globex.owner_id not in acme_ids


def test_cannot_read_another_tenants_entity_by_id(kernel):
    acme = provision(kernel, slug="acme")
    globex = provision(kernel, slug="globex")

    # Acme creates a team.
    team = kernel.sdk.identity.create_team(acme.ctx, name="Enterprise", member_user_ids=[])

    # Globex, using its own (fully-permissioned) context, cannot fetch it.
    # Fetch through the repository the service uses, under globex scope:
    from backend.repositories.memory.identity import InMemoryTeamRepository  # local import

    repo: InMemoryTeamRepository = kernel.services.identity._teams  # noqa: SLF001
    assert repo.find_by_id(team.id, globex.ctx) is None
    # But acme can.
    assert repo.find_by_id(team.id, acme.ctx) is not None


def test_writing_entity_into_foreign_tenant_is_rejected(kernel):
    acme = provision(kernel, slug="acme")
    globex = provision(kernel, slug="globex")

    repo = kernel.services.identity._teams  # noqa: SLF001
    # Hand-craft a team stamped with globex's tenant, try to create under acme ctx.
    rogue = Team(id=new_id("team"), name="rogue", tenant_id=globex.tenant_id, workspace_id=globex.workspace_id)
    with pytest.raises(TenantIsolationError):
        repo.create(rogue, acme.ctx)
