from __future__ import annotations

from dataclasses import dataclass
from typing import Any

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
