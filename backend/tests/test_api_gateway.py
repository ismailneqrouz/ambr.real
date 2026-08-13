"""End-to-end API gateway tests (require fastapi + httpx).

Exercises the full request flow: provision -> login -> authenticated calls with
the request pipeline, auth/authorization dependencies, workspace scoping, and the
external control-plane endpoints. Skips cleanly if FastAPI is not installed so the
pure-kernel suite still runs in minimal environments.
"""

from __future__ import annotations

import pytest

pytest.importorskip("fastapi")
from fastapi.testclient import TestClient  # noqa: E402

from backend.api.app import create_app  # noqa: E402
from backend.bootstrap import build_kernel  # noqa: E402
from backend.core.config import Settings  # noqa: E402


@pytest.fixture()
def client() -> TestClient:
    kernel = build_kernel(Settings(storage_mode="memory", event_bus_mode="memory"))
    return TestClient(create_app(kernel))


def _provision(client: TestClient, slug: str) -> dict:
    resp = client.post(
        "/api/v1/auth/provision",
        json={
            "name": slug.title(),
            "slug": slug,
            "owner_email": f"owner@{slug}.com",
            "owner_name": "Owner",
            "owner_password": "password12345",
        },
    )
    assert resp.status_code == 201, resp.text
    return resp.json()


def test_health(client):
    assert client.get("/health").json()["status"] == "ok"


def test_provision_login_me_flow(client):
    provisioned = _provision(client, "acme")
    token = provisioned["access_token"]

    me = client.get("/api/v1/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200, me.text
    body = me.json()
    assert body["tenant_id"] == provisioned["tenant_id"]
    assert "can_view_leads" in body["permissions"]
    assert len(body["workspaces"]) == 1


def test_request_id_header_present(client):
    resp = client.get("/health")
    assert resp.headers.get("X-Request-ID")


def test_unauthenticated_is_rejected(client):
    assert client.get("/api/v1/me").status_code == 401


def test_workspace_scoped_execution(client):
    provisioned = _provision(client, "acme")
    token = provisioned["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    workspaces = client.get("/api/v1/workspaces", headers=headers).json()
    ws_id = workspaces[0]["id"]
    headers["X-Workspace-ID"] = ws_id

    resp = client.post(
        "/api/v1/execution/agents",
        headers=headers,
        json={"agent_type": "sdr_outreach", "inputs": {"items": [1, 2]}},
    )
    assert resp.status_code == 202, resp.text
    assert resp.json()["execution_id"].startswith("agentexec_")


def test_cross_tenant_token_cannot_access_other_tenant(client):
    acme = _provision(client, "acme")
    _provision(client, "globex")  # side effect: creates owner@globex.com

    # Acme lists its users; globex's owner must not appear.
    acme_headers = {"Authorization": f"Bearer {acme['access_token']}"}
    users = client.get("/api/v1/users", headers=acme_headers).json()
    emails = {u["email"] for u in users}
    assert "owner@acme.com" in emails
    assert "owner@globex.com" not in emails
