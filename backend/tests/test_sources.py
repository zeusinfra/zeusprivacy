import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fastapi.testclient import TestClient
from app.main import app


def test_source_catalog_seed_and_filters():
    with TestClient(app) as client:
        seeded = client.post("/api/sources/seed")
        assert seeded.status_code == 200
        assert seeded.json()["created"] in {0, 41}
        sources = client.get("/api/sources?enabled=true").json()
        assert len(sources) >= 41
        hibp = next(item for item in sources if item["slug"] == "have-i-been-pwned")
        assert hibp["api_available"] == "true"
        assert hibp["api_documentation_url"] == "https://haveibeenpwned.com/API/V3"
        api_sources = client.get("/api/sources?api_available=true").json()
        assert {item["slug"] for item in api_sources} >= {"have-i-been-pwned", "have-i-been-pwned-passwords", "dehashed"}
        assert client.get("/api/sources?search=GitHub").json()[0]["slug"] == "github"


def test_hibp_requires_api_key_without_calling_external_service():
    with TestClient(app) as client:
        client.post("/api/sources/seed")
        created = client.post("/api/clients", json={"name": "Hibp Fixture"}).json()
        identity = client.post(f"/api/clients/{created['id']}/identities", json={"kind": "EMAIL", "value": "test@example.invalid"}).json()
        response = client.post("/api/connectors/hibp/check-email", json={"client_id": created["id"], "identity_id": identity["id"]})
        assert response.status_code == 503
        assert "HIBP_API_KEY" in response.json()["detail"]
        client.delete(f"/api/clients/{created['id']}")
