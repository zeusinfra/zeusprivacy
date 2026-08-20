"""Adaptador restritivo para o SpiderFoot executado somente em loopback.

O módulo não seleciona casos de uso amplos do SpiderFoot. Cada tipo de alvo
autorizado recebe uma allowlist curta de módulos passivos, públicos e sem
credenciais. Conteúdo bruto retornado pelo SpiderFoot é descartado após o hash
necessário para a cadeia de custódia de metadados.
"""

from __future__ import annotations

import hashlib
import html
import os
import re
from urllib.parse import urlsplit

import httpx


class ForensicAdapterError(RuntimeError):
    """Falha de comunicação ou contrato no serviço local SpiderFoot."""


class ForensicPolicyError(ValueError):
    """Alvo ou módulo incompatível com a política forense local."""


DEFAULT_BASE_URL = "http://127.0.0.1:5001"
REQUEST_TIMEOUT_SECONDS = float(os.getenv("ZEUS_FORENSIC_HTTP_TIMEOUT", "20"))

# Apenas módulos passivos, documentados e sem credenciais. Não há fallback para
# use cases globais do SpiderFoot, pois eles podem incluir fontes não revisadas.
MODULES_BY_TARGET_TYPE: dict[str, tuple[str, ...]] = {
    "EMAILADDR": ("sfp_gravatar",),
    "INTERNET_NAME": ("sfp_emailformat",),
    "USERNAME": ("sfp_github",),
}

IDENTITY_KIND_TO_TARGET_TYPE = {
    "EMAIL": "EMAILADDR",
    "EMAILADDR": "EMAILADDR",
    "DOMAIN": "INTERNET_NAME",
    "INTERNET_NAME": "INTERNET_NAME",
    "USERNAME": "USERNAME",
    "PHONE": "PHONE_NUMBER",
    "PHONE_NUMBER": "PHONE_NUMBER",
}

PUBLIC_URL_PATTERN = re.compile(r"(?:<SFURL>)?(https?://[^\s<>\"']+)", re.IGNORECASE)
DOMAIN_PATTERN = re.compile(r"^(?=.{1,253}$)(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}$", re.IGNORECASE)
PHONE_PATTERN = re.compile(r"^\+[0-9 .()\-]{6,30}$")


def spiderfoot_base_url() -> str:
    """Retorna uma URL válida estritamente limitada ao loopback IPv4."""

    configured = os.getenv("ZEUS_SPIDERFOOT_URL", DEFAULT_BASE_URL).rstrip("/")
    parsed = urlsplit(configured)
    if parsed.scheme != "http" or parsed.hostname != "127.0.0.1" or parsed.port not in {None, 5001}:
        raise ForensicPolicyError("O SpiderFoot deve permanecer acessível somente em http://127.0.0.1:5001")
    if parsed.path not in {"", "/"} or parsed.query or parsed.fragment:
        raise ForensicPolicyError("A URL do SpiderFoot não pode conter caminho, consulta ou fragmento")
    return configured


def target_type_for_identity(kind: str) -> str:
    target_type = IDENTITY_KIND_TO_TARGET_TYPE.get((kind or "").upper().strip())
    if not target_type:
        raise ForensicPolicyError("O tipo de identificador não é permitido pela política forense local")
    return target_type


def prepare_target(kind: str, value: str) -> tuple[str, str]:
    """Normaliza somente o necessário para o contrato do SpiderFoot."""

    target_type = target_type_for_identity(kind)
    target = (value or "").strip()
    if not target or len(target) > 320 or "\n" in target or "\r" in target:
        raise ForensicPolicyError("O identificador forense é inválido")

    if target_type == "EMAILADDR":
        if "@" not in target or target.count("@") != 1:
            raise ForensicPolicyError("O identificador de e-mail é inválido")
        return target.lower(), target_type
    if target_type == "INTERNET_NAME":
        domain = target.lower().rstrip(".")
        if not DOMAIN_PATTERN.fullmatch(domain):
            raise ForensicPolicyError("Para a varredura forense, informe um domínio válido sem protocolo ou caminho")
        return domain, target_type
    if target_type == "USERNAME":
        if '"' in target:
            raise ForensicPolicyError("O nome de usuário não pode conter aspas")
        # SpiderFoot reconhece USERNAME quando o alvo chega entre aspas.
        return f'"{target}"', target_type
    if target_type == "PHONE_NUMBER":
        if not PHONE_PATTERN.fullmatch(target):
            raise ForensicPolicyError("O telefone deve conter prefixo internacional, por exemplo +55")
        return target, target_type
    raise ForensicPolicyError("Tipo de alvo forense não permitido")


def allowlisted_modules(target_type: str) -> tuple[str, ...]:
    modules = MODULES_BY_TARGET_TYPE.get(target_type, ())
    if not modules:
        raise ForensicPolicyError(
            "Nenhum módulo público e sem credenciais foi liberado para este tipo de identificador; mantenha a revisão manual."
        )
    return modules


async def _request(method: str, path: str, *, params: dict | None = None, data: dict | None = None) -> object:
    base_url = spiderfoot_base_url()
    try:
        async with httpx.AsyncClient(timeout=REQUEST_TIMEOUT_SECONDS, follow_redirects=False) as client:
            response = await client.request(
                method,
                f"{base_url}{path}",
                params=params,
                data=data,
                headers={"Accept": "application/json", "User-Agent": "ZEUS-Privacy/3.0 local-forensic-adapter"},
            )
            response.raise_for_status()
            return response.json()
    except (httpx.HTTPError, ValueError) as error:
        raise ForensicAdapterError("O serviço SpiderFoot local não respondeu conforme esperado") from error


async def start_spiderfoot_scan(scan_name: str, kind: str, target: str) -> dict:
    """Cria uma varredura usando exclusivamente módulos explicitamente permitidos."""

    prepared_target, target_type = prepare_target(kind, target)
    modules = allowlisted_modules(target_type)
    payload = await _request(
        "POST",
        "/startscan",
        data={
            "scanname": scan_name,
            "scantarget": prepared_target,
            "modulelist": ",".join(modules),
            "typelist": "",
            "usecase": "",
        },
    )
    if not isinstance(payload, list) or len(payload) < 2 or payload[0] != "SUCCESS":
        raise ForensicAdapterError("O SpiderFoot recusou iniciar a varredura autorizada")
    return {"external_scan_id": str(payload[1]), "target_type": target_type, "modules": list(modules)}


async def get_spiderfoot_scan_status(external_scan_id: str) -> dict:
    payload = await _request("GET", "/scanstatus", params={"id": external_scan_id})
    if not isinstance(payload, list) or len(payload) < 6:
        raise ForensicAdapterError("A varredura não foi encontrada no SpiderFoot local")
    return {
        "external_scan_id": str(payload[0]),
        "name": str(payload[1]),
        "created_at": payload[2],
        "started_at": payload[3],
        "completed_at": payload[4],
        "status": str(payload[5]),
        "risk_matrix": payload[6] if len(payload) > 6 and isinstance(payload[6], dict) else {},
    }


def _public_source_url(event_data: str) -> str | None:
    """Extrai uma URL pública quando o evento a traz, sem reter o dado bruto."""

    match = PUBLIC_URL_PATTERN.search(event_data or "")
    if not match:
        return None
    candidate = html.unescape(match.group(1)).rstrip(".,;)")
    parsed = urlsplit(candidate)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        return None
    return candidate[:700]


async def get_spiderfoot_events(external_scan_id: str) -> list[dict]:
    """Traduz a resposta do SpiderFoot para metadados, descartando dados brutos."""

    payload = await _request("GET", "/scaneventresults", params={"id": external_scan_id, "eventType": "ALL", "filterfp": "true"})
    if not isinstance(payload, list):
        raise ForensicAdapterError("O SpiderFoot retornou eventos em formato inesperado")
    events: list[dict] = []
    for row in payload:
        if not isinstance(row, list) or len(row) < 11:
            continue
        raw_data = html.unescape(str(row[1] or ""))
        source_data = html.unescape(str(row[2] or ""))
        try:
            confidence = max(0.0, min(1.0, float(row[4]) / 100.0))
        except (TypeError, ValueError):
            confidence = 0.5
        risk = str(row[6] or "LOW").upper()
        if risk not in {"CRITICAL", "HIGH", "MEDIUM", "LOW", "INFO"}:
            risk = "LOW"
        events.append(
            {
                "observed_at": str(row[0] or ""),
                "module_name": str(row[3] or "spiderfoot"),
                "confidence": confidence,
                "risk": risk,
                "event_hash": str(row[7] or ""),
                "event_label": html.unescape(str(row[10] or "Evento SpiderFoot"))[:240],
                "source_url": _public_source_url(raw_data),
                "raw_data_sha256": hashlib.sha256(raw_data.encode("utf-8", errors="replace")).hexdigest(),
                "source_data_sha256": hashlib.sha256(source_data.encode("utf-8", errors="replace")).hexdigest(),
            }
        )
    return events
