from __future__ import annotations

from collections import defaultdict
from urllib.parse import urlsplit
import re


def _normalized(value: str | None) -> str:
    return re.sub(r"[^a-z0-9@.+_-]+", "", (value or "").casefold())


def _domain(url: str | None) -> str:
    try:
        return (urlsplit(url or "").hostname or "").casefold().removeprefix("www.")
    except ValueError:
        return ""


def _unique(values):
    return sorted({value for value in values if value})


def _confidence_factors(finding, source=None) -> list[dict]:
    factors = []
    if finding.identity_id or finding.related_identifier:
        factors.append({"key": "identifier_match", "label": "Ligação a um identificador consultado", "observed": True, "weight": 0.40})
    else:
        factors.append({"key": "identifier_match", "label": "Ligação a um identificador consultado", "observed": False, "weight": 0.00})
    if source and source.status == "ACTIVE":
        factors.append({"key": "source_verified", "label": "Fonte marcada como ativa/verificada", "observed": True, "weight": 0.15})
    else:
        factors.append({"key": "source_verified", "label": "Fonte marcada como ativa/verificada", "observed": False, "weight": 0.00})
    if source and source.api_available == "true":
        factors.append({"key": "official_api", "label": "Retorno por API oficial cadastrada", "observed": True, "weight": 0.15})
    else:
        factors.append({"key": "official_api", "label": "Retorno por API oficial cadastrada", "observed": False, "weight": 0.00})
    if finding.url and finding.title:
        factors.append({"key": "traceable_result", "label": "URL e título rastreáveis registrados", "observed": True, "weight": 0.10})
    else:
        factors.append({"key": "traceable_result", "label": "URL e título rastreáveis registrados", "observed": False, "weight": 0.00})
    if finding.review_decision == "MINE":
        factors.append({"key": "human_review_mine", "label": "Titular confirmou o candidato como próprio", "observed": True, "weight": 0.20})
    elif finding.review_decision in {"NOT_MINE", "UNSURE"}:
        factors.append({"key": "human_review", "label": "Candidato recebeu revisão humana", "observed": True, "weight": 0.00})
    return factors


def explain_finding_confidence(finding, source=None) -> dict:
    factors = _confidence_factors(finding, source)
    observed_weight = round(sum(item["weight"] for item in factors if item["observed"]), 2)
    return {
        "raw_confidence": round(float(finding.confidence or 0), 3),
        "observed_factor_score": observed_weight,
        "factors": factors,
        "interpretation": "A confiança é um indicador operacional; não confirma sozinha que o perfil ou conteúdo pertence à titular.",
        "review_effect": "A decisão MINE é confirmação da titular para o fluxo de remoção, não uma prova técnica adicional." if finding.review_decision == "MINE" else "A confirmação humana ainda é necessária antes de qualquer remoção.",
    }


def build_correlation(identities, findings) -> dict:
    identity_by_id = {identity.id: identity for identity in identities}
    identifier_groups = defaultdict(list)
    domain_groups = defaultdict(list)
    ignored_breaches = 0
    for finding in findings:
        if finding.category == "BREACH":
            ignored_breaches += 1
            continue
        identity = identity_by_id.get(finding.identity_id)
        value = finding.related_identifier or (identity.value if identity else "")
        normalized = _normalized(value)
        key = normalized or f"finding:{finding.id}"
        identifier_groups[key].append(finding)
        domain = _domain(finding.url)
        if domain:
            domain_groups[domain].append(finding)

    groups = []
    for key, items in identifier_groups.items():
        source_names = _unique([getattr(item.source, "name", None) for item in items])
        identifiers = _unique([item.related_identifier or getattr(identity_by_id.get(item.identity_id), "value", "") for item in items])
        categories = _unique([item.category for item in items])
        raw = sum(float(item.confidence or 0) for item in items) / max(1, len(items))
        corroboration = min(0.20, max(0, len(source_names) - 1) * 0.08)
        confidence = round(min(0.99, raw + corroboration), 3)
        factors = [
            {"key": "same_normalized_identifier", "label": "Mesmo identificador normalizado", "observed": bool(key and not key.startswith("finding:")), "count": len(items)},
            {"key": "independent_sources", "label": "Fontes distintas retornaram resultados", "observed": len(source_names) > 1, "count": len(source_names)},
            {"key": "traceable_findings", "label": "Achados com URL rastreável", "observed": all(bool(item.url) for item in items), "count": len(items)},
        ]
        groups.append({"group_key": key, "identifiers": identifiers, "source_names": source_names, "categories": categories, "finding_ids": [item.id for item in items], "findings_count": len(items), "confidence": confidence, "factors": factors, "explanation": "Os achados foram agrupados porque compartilham o mesmo identificador normalizado. Fontes independentes aumentam a prioridade de revisão, mas não confirmam identidade por si só."})

    cross_domains = []
    for domain, items in domain_groups.items():
        identifier_values = _unique([item.related_identifier for item in items])
        if len(identifier_values) < 2:
            continue
        cross_domains.append({"domain": domain, "finding_ids": [item.id for item in items], "identifiers": identifier_values, "source_names": _unique([getattr(item.source, "name", None) for item in items]), "confidence": round(sum(float(item.confidence or 0) for item in items) / len(items), 3), "explanation": "O mesmo domínio apareceu associado a identificadores diferentes. Isso é uma pista de correlação operacional e exige comparação manual do conteúdo."})

    groups.sort(key=lambda item: (-item["findings_count"], -item["confidence"], item["group_key"]))
    cross_domains.sort(key=lambda item: (-len(item["finding_ids"]), item["domain"]))
    return {
        "groups": groups,
        "cross_identifier_domains": cross_domains,
        "summary": {"findings_considered": sum(len(item) for item in identifier_groups.values()), "identifier_groups": len(groups), "cross_identifier_domains": len(cross_domains), "breach_findings_excluded": ignored_breaches},
        "disclaimer": "Correlação local é priorização de revisão. Não realiza reconhecimento facial, não presume que identificadores pertençam à mesma pessoa e não dispara remoção automaticamente.",
    }
