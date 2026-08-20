from pathlib import Path
import sys

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.database import SessionLocal
from app.main import app
from app.models import Finding


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client


def test_detailed_report_pdf(client):
    created = client.post("/api/clients", json={"name": "Relatório QA", "notes": "fixture"})
    assert created.status_code == 201
    client_id = created.json()["id"]
    identity = client.post(f"/api/clients/{client_id}/identities", json={"kind": "EMAIL", "value": "report@example.invalid"})
    assert identity.status_code == 201
    source = client.post("/api/sources", json={"name": "Fonte de relatório", "domain": "report.invalid", "category": "Other", "search_supported": False, "manual_action_required": True})
    assert source.status_code == 201
    with SessionLocal() as db:
        db.add(Finding(client_id=client_id, source_id=source.json()["id"], identity_id=identity.json()["id"], url="https://report.invalid/result", title="Resultado de QA", description="Registro de teste de integração", related_identifier="report@example.invalid", category="PROFILE", risk="HIGH", confidence=0.88, status="NEW"))
        db.commit()
    response = client.get(f"/api/reports/{client_id}")
    assert response.status_code == 200
    assert response.headers["content-type"] == "application/pdf"
    assert response.content.startswith(b"%PDF")
    assert len(response.content) > 5000
    deleted = client.delete(f"/api/clients/{client_id}")
    assert deleted.status_code == 200
    disabled = client.delete(f"/api/sources/{source.json()['id']}")
    assert disabled.status_code == 200
