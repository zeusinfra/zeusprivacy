import sys
from pathlib import Path

from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.main import app


def test_forensic_scan_accepts_only_authorized_identifier_and_keeps_metadata_only(monkeypatch):
    async def fake_start(scan_name, kind, target):
        assert scan_name.startswith("ZEUS-FORENSIC-")
        assert kind == "EMAIL"
        assert target == "owner@example.com"
        return {"external_scan_id": "sf-local-001", "target_type": "EMAILADDR", "modules": ["sfp_gravatar"]}

    async def fake_status(external_scan_id):
        assert external_scan_id == "sf-local-001"
        return {
            "external_scan_id": external_scan_id,
            "name": "ZEUS-FORENSIC-1",
            "created_at": "2026-08-20 12:00:00",
            "started_at": "2026-08-20 12:00:01",
            "completed_at": "2026-08-20 12:00:02",
            "status": "FINISHED",
            "risk_matrix": {},
        }

    async def fake_events(external_scan_id):
        assert external_scan_id == "sf-local-001"
        return [
            {
                "observed_at": "2026-08-20 12:00:02",
                "module_name": "sfp_gravatar",
                "confidence": 0.72,
                "risk": "LOW",
                "event_hash": "event-001",
                "event_label": "Perfil público candidato",
                "source_url": "https://public.example/profile",
                "raw_data_sha256": "a" * 64,
                "source_data_sha256": "b" * 64,
            }
        ]

    monkeypatch.setattr("app.main.start_spiderfoot_scan", fake_start)
    monkeypatch.setattr("app.main.get_spiderfoot_scan_status", fake_status)
    monkeypatch.setattr("app.main.get_spiderfoot_events", fake_events)

    with TestClient(app) as client:
        created_client = client.post("/api/clients", json={"name": "Escopo Forense", "notes": "fixture"})
        assert created_client.status_code == 201
        client_id = created_client.json()["id"]
        identity = client.post(
            f"/api/clients/{client_id}/identities",
            json={"kind": "EMAIL", "value": "owner@example.com", "source": "OPERATOR"},
        )
        assert identity.status_code == 201
        identity_id = identity.json()["id"]

        mismatch = client.post(
            "/api/forensic/scan",
            json={"client_id": client_id, "identity_id": identity_id, "target": "other@example.com", "confirm_authorized": True},
        )
        assert mismatch.status_code == 403

        created = client.post(
            "/api/forensic/scan",
            json={"client_id": client_id, "identity_id": identity_id, "target": "owner@example.com", "confirm_authorized": True},
        )
        assert created.status_code == 201
        run = created.json()
        assert run["status"] == "FINISHED"
        assert run["modules"] == ["sfp_gravatar"]
        assert run["findings_ingested"] == 1
        assert run["retention"] == "METADATA_ONLY"

        findings = client.get(f"/api/findings?client_id={client_id}")
        assert findings.status_code == 200
        forensic_finding = next(item for item in findings.json() if item["category"] == "FORENSIC_OSINT")
        assert forensic_finding["status"] == "REQUIRES_REVIEW"
        assert "conteúdo bruto" in forensic_finding["description"]

        evidence = client.get(f"/api/forensic/evidence/{forensic_finding['id']}")
        assert evidence.status_code == 200
        record = evidence.json()["evidence"][0]
        assert record["metadata"]["module_name"] == "sfp_gravatar"
        assert record["metadata"]["source_url"] == "https://public.example/profile"
        assert record["metadata"]["raw_data_sha256"] == "a" * 64
        assert "raw_data" not in record["metadata"]

        polled = client.get(f"/api/forensic/scans/{run['id']}")
        assert polled.status_code == 200
        assert polled.json()["findings_ingested"] == 1

        client.delete(f"/api/clients/{client_id}")
