"""End-to-end domain API tests (require fastapi + httpx)."""

from __future__ import annotations

import pytest

pytest.importorskip("fastapi")
from fastapi.testclient import TestClient  # noqa: E402

from backend.api.app import create_app  # noqa: E402
from backend.bootstrap import build_kernel  # noqa: E402
from backend.core.config import Settings  # noqa: E402


@pytest.fixture()
def client() -> TestClient:
    return TestClient(build_and_app())


def build_and_app():
    kernel = build_kernel(Settings(storage_mode="memory", event_bus_mode="memory"))
    return create_app(kernel)


def _auth(client: TestClient) -> dict:
    r = client.post("/api/v1/auth/provision", json={
        "name": "Acme", "slug": "acme", "owner_email": "o@acme.com",
        "owner_name": "O", "owner_password": "password12345"})
    token = r.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    ws = client.get("/api/v1/workspaces", headers=headers).json()[0]["id"]
    headers["X-Workspace-ID"] = ws
    return headers


def test_full_sales_flow_over_http(client):
    h = _auth(client)

    company = client.post("/api/v1/companies", headers=h, json={"name": "Nimbus", "domain": "nimbus.io"}).json()
    contact = client.post("/api/v1/contacts", headers=h, json={"name": "Jordan", "company_id": company["id"]}).json()
    lead = client.post("/api/v1/leads", headers=h, json={
        "company_id": company["id"], "contact_id": contact["id"], "source": "inbound"}).json()
    assert lead["status"] == "NEW"

    # Transition the lead.
    r = client.post(f"/api/v1/leads/{lead['id']}/transition", headers=h, json={"target_state": "QUALIFIED"})
    assert r.status_code == 200 and r.json()["status"] == "QUALIFIED"

    # Create a deal.
    deal = client.post("/api/v1/deals", headers=h, json={
        "company_id": company["id"], "lead_id": lead["id"], "value": 48000, "probability": 0.4}).json()
    assert deal["stage"] == "DISCOVERY"

    # Timeline for the lead has created + state_changed.
    tl = client.get(f"/api/v1/timeline/lead/{lead['id']}", headers=h).json()
    kinds = {e["event_type"] for e in tl}
    assert "created" in kinds and "state_changed" in kinds

    # Analytics overview reflects the data.
    ov = client.get("/api/v1/analytics/overview", headers=h).json()
    assert ov["leads"]["total"] == 1
    assert ov["deals"]["open"] == 1


def test_illegal_transition_returns_422(client):
    h = _auth(client)
    lead = client.post("/api/v1/leads", headers=h, json={"company_id": "c1", "source": "manual"}).json()
    r = client.post(f"/api/v1/leads/{lead['id']}/transition", headers=h, json={"target_state": "WON"})
    assert r.status_code == 422
    assert r.json()["error"]["code"] == "validation_error"


def test_domain_endpoints_require_workspace(client):
    # Authenticated but no X-Workspace-ID header -> rejected.
    r = client.post("/api/v1/auth/provision", json={
        "name": "Acme", "slug": "acme", "owner_email": "o@acme.com",
        "owner_name": "O", "owner_password": "password12345"})
    token = r.json()["access_token"]
    resp = client.get("/api/v1/companies", headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 403
