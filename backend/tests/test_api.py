import sys
from pathlib import Path
import pytest
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fastapi.testclient import TestClient
from app.main import app


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client


def test_health(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json()["mode"] == "local-first"


def test_dashboard_starts_without_fake_exposures(client):
    response = client.get("/api/dashboard")
    assert response.status_code == 200
    payload = response.json()
    assert payload["exposures"] == 0


def test_client_identity_and_scan_does_not_fabricate_findings(client):
    created = client.post("/api/clients", json={"name": "Teste Automatizado", "notes": "fixture"})
    assert created.status_code == 201
    client_id = created.json()["id"]
    identity = client.post(f"/api/clients/{client_id}/identities", json={"kind": "EMAIL", "value": "TESTE@EXAMPLE.INVALID"})
    assert identity.status_code == 201
    assert identity.json()["normalized_value"] == "teste@example.invalid"
    source = client.post("/api/sources", json={"name": "Fonte não configurada", "domain": "privacy.invalid", "category": "Other", "search_supported": False, "manual_action_required": True})
    assert source.status_code == 201
    scan = client.post("/api/scans", json={"client_id": client_id, "identity_ids": [identity.json()["id"]], "source_ids": [source.json()["id"]]})
    assert scan.status_code == 201
    assert scan.json()["findings_count"] == 0
    assert scan.json()["warnings"]
    deleted = client.delete(f"/api/clients/{client_id}")
    assert deleted.status_code == 200
    disabled = client.delete(f"/api/sources/{source.json()['id']}")
    assert disabled.status_code == 200
