from hashlib import sha1
from urllib.parse import quote
from typing import Any
import httpx
from .base import ConnectorResult

BASE_URL = "https://haveibeenpwned.com/api/v3"
PASSWORDS_URL = "https://api.pwnedpasswords.com/range"
USER_AGENT = "ZEUS-Privacy/1.0 (local authorized audit)"


class HIBPConfigurationError(RuntimeError):
    pass


class HIBPApiError(RuntimeError):
    pass


async def check_email_breach(email: str, api_key: str) -> list[dict]:
    if not api_key:
        raise HIBPConfigurationError("HIBP_API_KEY não configurada")
    url = f"{BASE_URL}/breachedaccount/{quote(email.strip(), safe='')}"
    headers = {"hibp-api-key": api_key, "user-agent": USER_AGENT}
    async with httpx.AsyncClient(timeout=20, follow_redirects=True, headers=headers) as client:
        response = await client.get(url, params={"truncateResponse": "false"})
    if response.status_code == 404:
        return []
    if response.status_code != 200:
        raise HIBPApiError(f"HIBP retornou HTTP {response.status_code}")
    results = []
    for item in response.json():
        results.append({
            "breach_name": item.get("Name"),
            "domain": item.get("Domain"),
            "breach_date": item.get("BreachDate"),
            "data_classes": item.get("DataClasses", []),
            "verified": item.get("IsVerified", False),
            "sensitive": item.get("IsSensitive", False),
        })
    return results


class HIBPConnector:
    name = "Have I Been Pwned"
    version = "3"
    capabilities = frozenset({"BREACH", "DISCOVERY"})

    async def discover(self, query: str, **kwargs: Any) -> ConnectorResult:
        records = await check_email_breach(query, kwargs.get("api_key", ""))
        return ConnectorResult(source_slug="have-i-been-pwned", records=records)

    async def verify(self, record: dict[str, Any], **kwargs: Any) -> ConnectorResult:
        return ConnectorResult(source_slug="have-i-been-pwned", records=[record])

    async def get_evidence(self, record: dict[str, Any], **kwargs: Any) -> ConnectorResult:
        return ConnectorResult(source_slug="have-i-been-pwned", evidence=[record])

    async def request_removal(self, record: dict[str, Any], **kwargs: Any) -> ConnectorResult:
        return ConnectorResult(source_slug="have-i-been-pwned", warnings=["HIBP não remove a fonte original; siga o procedimento oficial da organização afetada."])

    async def check_removal_status(self, record: dict[str, Any], **kwargs: Any) -> ConnectorResult:
        return ConnectorResult(source_slug="have-i-been-pwned", warnings=["Status de remoção depende da fonte original e requer verificação manual."])


async def check_pwned_password(password: str) -> dict:
    # A senha é usada apenas em memória; nenhuma senha ou hash completo é persistido.
    digest = sha1(password.encode("utf-8")).hexdigest().upper()
    prefix, suffix = digest[:5], digest[5:]
    async with httpx.AsyncClient(timeout=15, follow_redirects=True, headers={"user-agent": USER_AGENT}) as client:
        response = await client.get(f"{PASSWORDS_URL}/{prefix}")
    if response.status_code != 200:
        raise HIBPApiError(f"Pwned Passwords retornou HTTP {response.status_code}")
    for line in response.text.splitlines():
        candidate, _, count = line.partition(":")
        if candidate.upper() == suffix:
            return {"pwned": True, "count": int(count or 0)}
    return {"pwned": False, "count": 0}
