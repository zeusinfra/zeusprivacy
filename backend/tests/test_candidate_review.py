import sys
from pathlib import Path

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


def test_candidate_review_requires_human_confirmation_before_removal(client):
    created = client.post("/api/clients", json={"name": "Cliente Revisão", "notes": "fixture"})
    assert created.status_code == 201
    client_id = created.json()["id"]

    identity = client.post(
        f"/api/clients/{client_id}/identities",
        json={"kind": "NAME", "value": "Cliente Revisão"},
    )
    assert identity.status_code == 201

    source = client.post(
        "/api/sources",
        json={
            "name": "Fonte Candidata Oficial",
            "domain": "candidate.example",
            "category": "DATING_PLATFORM",
            "removal_supported": True,
            "removal_method": "MANUAL",
            "account_deletion_url": "https://candidate.example/delete",
            "manual_action_required": True,
        },
    )
    assert source.status_code == 201

    with SessionLocal() as db:
        finding = Finding(
            client_id=client_id,
            source_id=source.json()["id"],
            identity_id=identity.json()["id"],
            url="https://candidate.example/profile/1",
            title="Perfil candidato",
            description="Resultado público para revisão humana.",
            related_identifier="Cliente Revisão",
            category="DATING_PLATFORM",
            risk="MEDIUM",
            confidence=0.72,
            status="REQUIRES_REVIEW",
        )
        db.add(finding)
        db.commit()
        finding_id = finding.id

    report = client.get(f"/api/clients/{client_id}/candidate-report")
    assert report.status_code == 200
    assert report.json()["ready_for_discovery"] is True
    assert report.json()["candidates"][0]["review_decision"] is None

    blocked = client.post(
        "/api/removals",
        json={"finding_id": finding_id, "confirm": True},
    )
    assert blocked.status_code == 400

    reviewed = client.patch(
        f"/api/findings/{finding_id}/review",
        json={"decision": "MINE", "note": "Confirmado pela cliente."},
    )
    assert reviewed.status_code == 200
    assert reviewed.json()["review_decision"] == "MINE"
    assert reviewed.json()["status"] == "REQUIRES_REVIEW"

    double_confirmation_required = client.post(
        "/api/removals",
        json={"finding_id": finding_id, "confirm": False},
    )
    assert double_confirmation_required.status_code == 400

    removal = client.post(
        "/api/removals",
        json={"finding_id": finding_id, "confirm": True},
    )
    assert removal.status_code == 201
    assert removal.json()["status"] == "PENDING_HUMAN_ACTION"
    assert removal.json()["official_url"] == "https://candidate.example/delete"
