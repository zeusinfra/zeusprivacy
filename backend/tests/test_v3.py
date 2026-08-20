import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fastapi.testclient import TestClient
from app.database import SessionLocal
from app.main import app
from app.models import Finding


def test_case_evidence_graph_risk_and_privacy_score():
    with TestClient(app) as client:
        created = client.post("/api/clients", json={"name": "V3 Integration"}).json()
        client_id = created["id"]
        case = client.post(f"/api/clients/{client_id}/cases", json={"title": "Auditoria V3", "priority": "HIGH"})
        assert case.status_code == 201
        case_payload = case.json()
        assert case_payload["case_key"].startswith("CASE-")
        identity = client.post(f"/api/clients/{client_id}/identities", json={"kind": "EMAIL", "value": "v3@example.invalid", "confidence": 0.9, "source": "OPERATOR"}).json()
        with SessionLocal() as db:
            finding = Finding(client_id=client_id, case_id=case_payload["id"], identity_id=identity["id"], url="https://source.invalid/result", title="Resultado de teste", description="Metadados de integração", related_identifier=identity["value"], category="EMAIL", risk="HIGH", confidence=0.9, status="NEW")
            db.add(finding); db.commit(); db.refresh(finding)
            finding_id = finding.id
        evidence = client.post("/api/evidence", json={"finding_id": finding_id, "content": "conteúdo mínimo de evidência", "url": "https://source.invalid/result", "metadata": {"method": "TEST"}})
        assert evidence.status_code == 201
        checked = client.post(f"/api/evidence/{evidence.json()['id']}/verify")
        assert checked.status_code == 200
        assert checked.json()["valid"] is True
        graph = client.get(f"/api/clients/{client_id}/identity-graph")
        assert graph.status_code == 200
        assert graph.json()["nodes"]
        risk = client.post(f"/api/clients/{client_id}/risk-score")
        assert risk.status_code == 200
        assert risk.json()["level"] in {"LOW", "MODERATE", "HIGH", "VERY_HIGH", "CRITICAL"}
        privacy = client.post(f"/api/clients/{client_id}/privacy-score")
        assert privacy.status_code == 200
        assert 0 <= privacy.json()["score"] <= 100
        timeline = client.get(f"/api/cases/{case_payload['id']}")
        assert timeline.status_code == 200
        assert timeline.json()["timeline"]
        client.delete(f"/api/clients/{client_id}")
