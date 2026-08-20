import io
import sys
from pathlib import Path

from PIL import Image
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.connectors.image_search import ImageSearchHit
from app.main import app


def _image_bytes():
    output = io.BytesIO()
    Image.new("RGB", (96, 96), (80, 120, 180)).save(output, format="JPEG")
    return output.getvalue()


def test_image_search_requires_consent_and_keeps_manual_sources(monkeypatch):
    async def fake_search(*args, **kwargs):
        return [
            ImageSearchHit("https://public.example/photo", "Página pública", "Correspondência", 0.96, "TOTAL"),
            ImageSearchHit("https://public.example/similar", "Imagem semelhante", "Semelhança", 0.45, "VISUALMENTE SEMELHANTE"),
        ]

    monkeypatch.setattr("app.main.search_google_vision", fake_search)
    with TestClient(app) as client:
        created = client.post("/api/clients", json={"name": "Imagem Autorizada", "notes": "fixture"})
        assert created.status_code == 201
        client_id = created.json()["id"]

        denied = client.post(f"/api/clients/{client_id}/image-assets", files={"file": ("photo.jpg", _image_bytes(), "image/jpeg")}, data={"consent_confirmed": "false"})
        assert denied.status_code == 400

        uploaded = client.post(f"/api/clients/{client_id}/image-assets", files={"file": ("photo.jpg", _image_bytes(), "image/jpeg")}, data={"consent_confirmed": "true"})
        assert uploaded.status_code == 201
        asset = uploaded.json()
        assert len(asset["sha256"]) == 64
        assert asset["phash"]
        assert asset["dhash"]
        assert asset["whash"]
        assert asset["colorhash"]
        assert asset["corpus_role"] == "QUERY"

        reference = client.post(f"/api/clients/{client_id}/image-assets", files={"file": ("public.jpg", _image_bytes(), "image/jpeg")}, data={"consent_confirmed": "true", "corpus_role": "REFERENCE", "source_url": "https://public.example/photo", "source_title": "Página pública autorizada"})
        assert reference.status_code == 201
        assert reference.json()["corpus_role"] == "REFERENCE"
        matches = client.get(f"/api/image-assets/{asset['id']}/local-matches")
        assert matches.status_code == 200
        assert matches.json()["matches"]
        assert matches.json()["matches"][0]["asset_id"] == reference.json()["id"]
        assert matches.json()["matches"][0]["similarity_percent"] >= 90
        assert matches.json()["matches"][0]["classification"] == "EXACT_DUPLICATE"
        assert matches.json()["matches"][0]["score_breakdown"]["regions"] == "30%"

        sources = client.get("/api/sources").json()
        vision = next(item for item in sources if item["slug"] == "google-cloud-vision-web")
        manual = next(item for item in sources if item["slug"] == "pimeyes")

        missing_confirmation = client.post(f"/api/image-assets/{asset['id']}/search", json={"source_ids": [vision["id"]], "confirm_public_search": False})
        assert missing_confirmation.status_code == 400

        searched = client.post(f"/api/image-assets/{asset['id']}/search", json={"source_ids": [vision["id"], manual["id"]], "confirm_public_search": True})
        assert searched.status_code == 201
        assert searched.json()["findings_count"] == 2
        assert {run["status"] for run in searched.json()["runs"]} == {"COMPLETED", "MANUAL_REQUIRED"}

        findings = client.get(f"/api/image-assets/{asset['id']}/findings")
        assert findings.status_code == 200
        assert len(findings.json()) == 2
        first = findings.json()[0]
        assert first["category"] == "IMAGE_SEARCH"
        assert first["review_decision"] is None

        reviewed = client.patch(f"/api/findings/{first['id']}/review", json={"decision": "MINE", "note": "Confirmado pela titular"})
        assert reviewed.status_code == 200
        blocked = client.post("/api/removals", json={"finding_id": first["id"], "method": "MANUAL", "confirm": True})
        assert blocked.status_code == 409

        deleted = client.delete(f"/api/clients/{client_id}")
        assert deleted.status_code == 200


def test_faceseek_requires_external_transfer_confirmation_and_public_url(monkeypatch):
    async def fake_faceseek(image_url, *args, **kwargs):
        assert image_url == "https://public.example/reference.jpg"
        return [ImageSearchHit("https://public.example/match", "Candidato FaceSeek", "Candidato técnico", 0.6, "FACESEEK_CANDIDATE")]

    monkeypatch.setattr("app.main.search_faceseek_public_url", fake_faceseek)
    with TestClient(app) as client:
        created = client.post("/api/clients", json={"name": "Busca externa autorizada", "notes": "fixture"})
        client_id = created.json()["id"]
        uploaded = client.post(
            f"/api/clients/{client_id}/image-assets",
            files={"file": ("reference.jpg", _image_bytes(), "image/jpeg")},
            data={"consent_confirmed": "true", "corpus_role": "REFERENCE", "source_url": "https://public.example/reference.jpg"},
        )
        assert uploaded.status_code == 201
        sources = client.get("/api/sources").json()
        faceseek = next(item for item in sources if item["slug"] == "faceseek-face-search")

        blocked = client.post(f"/api/image-assets/{uploaded.json()['id']}/search", json={"source_ids": [faceseek["id"]], "confirm_public_search": True})
        assert blocked.status_code == 400

        searched = client.post(
            f"/api/image-assets/{uploaded.json()['id']}/search",
            json={"source_ids": [faceseek["id"]], "confirm_public_search": True, "confirm_external_biometric_transfer": True},
        )
        assert searched.status_code == 201
        assert searched.json()["findings_count"] == 1
        findings = client.get(f"/api/image-assets/{uploaded.json()['id']}/findings").json()
        assert findings[0]["status"] == "REQUIRES_REVIEW"
        assert findings[0]["review_decision"] is None
