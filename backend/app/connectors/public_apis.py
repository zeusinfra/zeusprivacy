from __future__ import annotations

from typing import Any
from urllib.parse import quote

import httpx

from ..scanners.base import SearchHit


USER_AGENT = "ZEUS-Privacy/1.0 (local authorized privacy audit)"


class OfficialApiConfigurationError(RuntimeError):
    pass


class OfficialApiError(RuntimeError):
    pass


async def search_github(identifier: str, identity_kind: str = "", token: str = "") -> list[SearchHit]:
    value = identifier.strip()
    if not value:
        return []
    headers = {"Accept": "application/vnd.github+json", "User-Agent": USER_AGENT}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    async with httpx.AsyncClient(timeout=20, follow_redirects=True, headers=headers) as client:
        if identity_kind.upper() in {"USERNAME", "ALIAS"}:
            response = await client.get(f"https://api.github.com/users/{quote(value, safe='')}")
            if response.status_code == 404:
                return []
            if response.status_code != 200:
                raise OfficialApiError(f"GitHub retornou HTTP {response.status_code}")
            item = response.json()
            return [_github_hit(item, 0.90)]
        response = await client.get("https://api.github.com/search/users", params={"q": value, "per_page": 25})
        if response.status_code != 200:
            raise OfficialApiError(f"GitHub retornou HTTP {response.status_code}")
        items = response.json().get("items", [])
        return [_github_hit(item, 0.70) for item in items if item.get("html_url")]


def _github_hit(item: dict[str, Any], confidence: float) -> SearchHit:
    login = item.get("login") or "GitHub user"
    url = item.get("html_url") or f"https://github.com/{quote(login, safe='')}"
    description = f"Perfil público GitHub · tipo: {item.get('type') or 'User'}"
    return SearchHit(url=url, title=f"GitHub · {login}", description=description, confidence=confidence)


async def search_youtube(identifier: str, api_key: str = "") -> list[SearchHit]:
    if not api_key:
        raise OfficialApiConfigurationError("YOUTUBE_API_KEY não configurada")
    value = identifier.strip()
    if not value:
        return []
    headers = {"Accept": "application/json", "User-Agent": USER_AGENT}
    params = {"part": "snippet", "q": value, "type": "channel", "maxResults": 25, "safeSearch": "strict", "key": api_key}
    async with httpx.AsyncClient(timeout=20, follow_redirects=True, headers=headers) as client:
        response = await client.get("https://www.googleapis.com/youtube/v3/search", params=params)
    if response.status_code != 200:
        try:
            reason = response.json().get("error", {}).get("errors", [{}])[0].get("reason")
        except (ValueError, IndexError, AttributeError):
            reason = None
        suffix = f" ({reason})" if reason else ""
        raise OfficialApiError(f"YouTube Data API retornou HTTP {response.status_code}{suffix}")
    hits: list[SearchHit] = []
    for item in response.json().get("items", []):
        channel_id = (item.get("id") or {}).get("channelId")
        snippet = item.get("snippet") or {}
        if not channel_id:
            continue
        hits.append(SearchHit(url=f"https://www.youtube.com/channel/{channel_id}", title=f"YouTube · {snippet.get('title') or 'Canal'}", description=snippet.get("description") or "Canal público retornado pela YouTube Data API.", confidence=0.68))
    return hits


async def search_x(identifier: str, identity_kind: str, bearer_token: str) -> list[SearchHit]:
    if not bearer_token:
        raise OfficialApiConfigurationError("X_BEARER_TOKEN não configurado")
    if identity_kind.upper() not in {"USERNAME", "ALIAS"}:
        return []
    username = identifier.strip().lstrip("@").split("/")[-1]
    headers = {"Authorization": f"Bearer {bearer_token}", "User-Agent": USER_AGENT}
    params = {"user.fields": "description,created_at,public_metrics,profile_image_url,url,verified"}
    async with httpx.AsyncClient(timeout=20, follow_redirects=True, headers=headers) as client:
        response = await client.get(f"https://api.x.com/2/users/by/username/{quote(username, safe='')}", params=params)
    if response.status_code == 404:
        return []
    if response.status_code != 200:
        raise OfficialApiError(f"X API retornou HTTP {response.status_code}")
    item = response.json().get("data") or {}
    if not item.get("id"):
        return []
    description = item.get("description") or "Perfil público retornado pela API oficial X."
    return [SearchHit(url=item.get("url") or f"https://x.com/{username}", title=f"X · @{item.get('username') or username}", description=description, confidence=0.82)]


async def _reddit_access_token(client_id: str, client_secret: str, user_agent: str) -> str:
    if not client_id or not client_secret or not user_agent:
        raise OfficialApiConfigurationError("REDDIT_CLIENT_ID, REDDIT_CLIENT_SECRET e REDDIT_USER_AGENT são obrigatórios")
    headers = {"User-Agent": user_agent}
    async with httpx.AsyncClient(timeout=20, follow_redirects=True, headers=headers, auth=(client_id, client_secret)) as client:
        response = await client.post("https://www.reddit.com/api/v1/access_token", data={"grant_type": "client_credentials"})
    if response.status_code != 200:
        raise OfficialApiError(f"Reddit OAuth retornou HTTP {response.status_code}")
    token = response.json().get("access_token")
    if not token:
        raise OfficialApiError("Reddit OAuth não retornou access_token")
    return token


async def search_reddit(identifier: str, identity_kind: str, client_id: str, client_secret: str, user_agent: str) -> list[SearchHit]:
    if identity_kind.upper() not in {"USERNAME", "ALIAS"}:
        return []
    username = identifier.strip().lstrip("@").split("/")[-1]
    token = await _reddit_access_token(client_id, client_secret, user_agent)
    headers = {"Authorization": f"Bearer {token}", "User-Agent": user_agent}
    async with httpx.AsyncClient(timeout=20, follow_redirects=True, headers=headers) as client:
        response = await client.get(f"https://oauth.reddit.com/user/{quote(username, safe='')}/about")
    if response.status_code == 404:
        return []
    if response.status_code != 200:
        raise OfficialApiError(f"Reddit API retornou HTTP {response.status_code}")
    data = (response.json().get("data") or {})
    if not data:
        return []
    return [SearchHit(url=f"https://www.reddit.com/user/{username}/", title=f"Reddit · u/{username}", description="Perfil público retornado pela Reddit Data API.", confidence=0.80)]
