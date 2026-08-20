from __future__ import annotations

from dataclasses import dataclass
import ipaddress
import json
from typing import Any
from urllib.parse import urlparse

import httpx


class ImageSearchConfigurationError(RuntimeError):
    """Raised when an official image-search credential is not configured."""


@dataclass(frozen=True)
class ImageSearchHit:
    url: str
    title: str
    description: str
    confidence: float
    match_type: str


VISION_ENDPOINT = "https://vision.googleapis.com/v1/images:annotate"
FACESEEK_DEFAULT_HOST = "https://faceseek.online"


def _add_hit(hits: list[ImageSearchHit], seen: set[str], item: dict[str, Any], match_type: str, confidence: float, title: str = "") -> None:
    url = str(item.get("url") or "").strip()
    if not (url.startswith("https://") or url.startswith("http://")) or url in seen:
        return
    seen.add(url)
    page_title = str(item.get("pageTitle") or title or "Imagem correspondente").strip()
    hits.append(ImageSearchHit(
        url=url,
        title=page_title[:240],
        description=(
            f"Web Detection retornou uma correspondência {match_type.lower()} para a imagem enviada. "
            "O resultado é público/candidato e não confirma a identidade da pessoa retratada."
        ),
        confidence=confidence,
        match_type=match_type,
    ))


async def search_google_vision(
    image_bytes: bytes,
    api_key: str = "",
    access_token: str = "",
    max_results: int = 20,
) -> list[ImageSearchHit]:
    """Search public web references through Google's documented Web Detection API.

    The adapter does not use Google Lens, browser automation, scraping, or face
    identification. It returns only URLs reported by the official Web Detection
    feature and treats every URL as an unverified candidate.
    """
    if not image_bytes:
        raise ValueError("A imagem enviada está vazia")
    if not api_key and not access_token:
        raise ImageSearchConfigurationError("GOOGLE_VISION_API_KEY ou GOOGLE_VISION_ACCESS_TOKEN não configurado")

    request_body = {
        "requests": [{
            "image": {"content": __import__("base64").b64encode(image_bytes).decode("ascii")},
            "features": [{"type": "WEB_DETECTION", "maxResults": max(1, min(max_results, 50))}],
        }]
    }
    headers = {"Content-Type": "application/json"}
    params = {}
    if access_token:
        headers["Authorization"] = f"Bearer {access_token}"
    else:
        params["key"] = api_key

    async with httpx.AsyncClient(timeout=httpx.Timeout(35.0, connect=10.0)) as client:
        response = await client.post(VISION_ENDPOINT, params=params, headers=headers, json=request_body)
        if response.status_code in {401, 403}:
            raise ImageSearchConfigurationError("Credencial do Google Cloud Vision inválida ou sem permissão")
        response.raise_for_status()
        payload = response.json()

    first = (payload.get("responses") or [{}])[0]
    if first.get("error"):
        raise httpx.HTTPError(str(first["error"]))
    detection = first.get("webDetection") or {}
    hits: list[ImageSearchHit] = []
    seen: set[str] = set()

    for item in detection.get("pagesWithMatchingImages") or []:
        _add_hit(hits, seen, item, "PÁGINA COM IMAGEM", 0.92)
    for item in detection.get("fullMatchingImages") or []:
        _add_hit(hits, seen, item, "TOTAL", 0.96)
    for item in detection.get("partialMatchingImages") or []:
        _add_hit(hits, seen, item, "PARCIAL", 0.82)
    for item in detection.get("visuallySimilarImages") or []:
        _add_hit(hits, seen, item, "VISUALMENTE SEMELHANTE", 0.45)

    return hits[:max_results]


def _valid_public_https_url(value: str) -> bool:
    parsed = urlparse(value.strip())
    if parsed.scheme != "https" or not parsed.hostname:
        return False
    hostname = parsed.hostname.lower()
    if hostname in {"localhost", "localhost.localdomain"} or hostname.endswith(".local"):
        return False
    try:
        address = ipaddress.ip_address(hostname)
        return not (address.is_private or address.is_loopback or address.is_link_local or address.is_reserved)
    except ValueError:
        return True


def _faceseek_event_hits(value: Any, max_results: int) -> list[ImageSearchHit]:
    """Extract only public result links from a documented Gradio event payload.

    FaceSeek does not document a stable result schema in its public repository.
    This conservative reader therefore retains URL/title/score-like fields only and
    ignores arbitrary response content, images and identity claims.
    """
    records: list[dict[str, Any]] = []

    def visit(item: Any) -> None:
        if isinstance(item, dict):
            records.append(item)
            for child in item.values():
                visit(child)
        elif isinstance(item, list):
            for child in item:
                visit(child)

    visit(value)
    hits: list[ImageSearchHit] = []
    seen: set[str] = set()
    for item in records:
        url = str(item.get("url") or item.get("link") or item.get("source_url") or item.get("href") or "").strip()
        if not _valid_public_https_url(url) or url in seen:
            continue
        seen.add(url)
        raw_score = item.get("confidence", item.get("score", item.get("similarity", 0.4)))
        try:
            confidence = max(0.0, min(float(raw_score), 1.0))
        except (TypeError, ValueError):
            confidence = 0.4
        title = str(item.get("title") or item.get("name") or "Candidato público FaceSeek").strip()[:240]
        hits.append(ImageSearchHit(
            url=url,
            title=title,
            description="Resultado retornado pelo FaceSeek para uma URL pública autorizada. É apenas um candidato técnico e não confirma a identidade da pessoa retratada.",
            confidence=confidence,
            match_type="FACESEEK_CANDIDATE",
        ))
        if len(hits) >= max_results:
            break
    return hits


async def search_faceseek_public_url(
    image_url: str,
    api_key: str = "",
    api_host: str = "",
    max_results: int = 20,
) -> list[ImageSearchHit]:
    """Run the documented FaceSeek Gradio flow only with a public HTTPS image URL.

    Local image bytes are never uploaded by this adapter. The caller must provide
    a public image URL already documented in the authorized case. The provider is
    external and all returned links remain unverified candidates.
    """
    if not api_key:
        raise ImageSearchConfigurationError("FACESEEK_API_KEY não configurada")
    if not _valid_public_https_url(image_url):
        raise ValueError("FaceSeek aceita somente uma URL HTTPS pública e autorizada; imagens locais não são enviadas ao provedor")
    host = (api_host or FACESEEK_DEFAULT_HOST).strip().rstrip("/")
    if not _valid_public_https_url(host):
        raise ImageSearchConfigurationError("FACESEEK_API_HOST deve usar HTTPS público")

    start_url = f"{host}/gradio_api/call/search_face"
    request_body = {"data": [{"path": image_url}, api_key, True]}
    async with httpx.AsyncClient(timeout=httpx.Timeout(55.0, connect=10.0), follow_redirects=False) as client:
        started = await client.post(start_url, json=request_body)
        if started.status_code in {401, 403}:
            raise ImageSearchConfigurationError("Credencial FaceSeek inválida, sem saldo ou sem permissão")
        started.raise_for_status()
        payload = started.json()
        event_id = str(payload.get("event_id") or "").strip()
        if not event_id:
            raise httpx.HTTPError("FaceSeek não retornou um identificador de evento compatível")
        result = await client.get(f"{start_url}/{event_id}")
        if result.status_code in {401, 403}:
            raise ImageSearchConfigurationError("Credencial FaceSeek inválida, sem saldo ou sem permissão")
        result.raise_for_status()

    event_payload: Any = None
    for line in result.text.splitlines():
        if line.startswith("data:"):
            try:
                event_payload = json.loads(line.removeprefix("data:").strip())
            except json.JSONDecodeError:
                continue
    if event_payload is None:
        raise httpx.HTTPError("FaceSeek retornou um evento sem dados JSON reconhecíveis")
    return _faceseek_event_hits(event_payload, max(1, min(max_results, 20)))
