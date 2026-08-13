"""Workspace isolation — within one tenant, workspaces don't share operational data."""

from __future__ import annotations

from backend.tests.conftest import provision


def test_sessions_are_scoped_to_workspace(kernel):
    acme = provision(kernel, slug="acme")

    # Create a second workspace and a context bound to it (same owner/tenant).
    ws2 = kernel.sdk.identity.create_workspace(acme.ctx, name="EMEA", slug="emea")
    ctx_ws1 = acme.ctx
    ctx_ws2 = acme.ctx.with_workspace(ws2.id)

    s1 = kernel.sdk.sessions.start(ctx_ws1, kind="web")
    s2 = kernel.sdk.sessions.start(ctx_ws2, kind="web")

    # Listing in ws1 shows s1 only; ws2 shows s2 only.
    ws1_ids = {s.id for s in kernel.sdk.sessions._s.list_active(ctx_ws1)}  # noqa: SLF001
    ws2_ids = {s.id for s in kernel.sdk.sessions._s.list_active(ctx_ws2)}  # noqa: SLF001
    assert s1.id in ws1_ids and s1.id not in ws2_ids
    assert s2.id in ws2_ids and s2.id not in ws1_ids


def test_session_from_other_workspace_is_not_fetchable(kernel):
    acme = provision(kernel, slug="acme")
    ws2 = kernel.sdk.identity.create_workspace(acme.ctx, name="EMEA", slug="emea")
    ctx_ws2 = acme.ctx.with_workspace(ws2.id)

    s1 = kernel.sdk.sessions.start(acme.ctx, kind="web")

    # From ws2, fetching a ws1 session behaves as not found.
    from backend.core.errors import NotFoundError
    import pytest

    with pytest.raises(NotFoundError):
        kernel.sdk.sessions.get(ctx_ws2, s1.id)
