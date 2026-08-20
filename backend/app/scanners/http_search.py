from urllib.parse import quote_plus, urlparse
import httpx
from bs4 import BeautifulSoup
from .base import SearchHit

class ConfiguredHttpSearchConnector:
    def __init__(self, url_template: str, timeout: float = 15.0):
        self.url_template = url_template
        self.timeout = timeout

    async def search(self, identifier: str) -> list[SearchHit]:
        url = self.url_template.format(query=quote_plus(identifier))
        async with httpx.AsyncClient(follow_redirects=True, timeout=self.timeout, headers={"User-Agent": "ZEUS-Privacy/1.0 (authorized privacy audit)"}) as client:
            response = await client.get(url)
            response.raise_for_status()
        soup = BeautifulSoup(response.text, "html.parser")
        search_host = (urlparse(url).hostname or "").lower().removeprefix("www.")
        navigation_labels = {"web", "images", "videos", "maps", "news", "shopping", "settings", "privacy", "terms", "help", "sign in", "saiba mais"}
        hits: list[SearchHit] = []
        seen: set[str] = set()
        for anchor in soup.select("a[href]"):
            href = anchor.get("href", "").strip()
            parsed = urlparse(href)
            result_host = (parsed.hostname or "").lower().removeprefix("www.")
            if parsed.scheme not in {"http", "https"} or href in seen:
                continue
            # Bing e Google usam redirecionamentos e links de navegação no mesmo domínio.
            # Esses links não são resultados sobre o identificador e não devem virar findings.
            if result_host == search_host or result_host.endswith(f".{search_host}"):
                continue
            text = " ".join(anchor.get_text(" ", strip=True).split())
            if not text or text.casefold() in navigation_labels:
                continue
            seen.add(href)
            parent_text = " ".join(anchor.parent.get_text(" ", strip=True).split())[:500] if anchor.parent else text
            hits.append(SearchHit(url=href, title=text[:240], description=parent_text, confidence=0.55))
            if len(hits) >= 25:
                break
        return hits

    async def inspect(self, result: SearchHit) -> SearchHit:
        return result

    async def verify(self, result: SearchHit) -> SearchHit:
        return result
