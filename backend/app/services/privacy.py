import re
from collections import Counter

RISK_ORDER = {"CRITICAL": 4, "HIGH": 3, "MEDIUM": 2, "LOW": 1}

def normalize_identifier(kind: str, value: str) -> str:
    value = value.strip()
    kind = kind.upper()
    if kind == "EMAIL":
        return value.casefold()
    if kind == "PHONE":
        return re.sub(r"\D", "", value)
    if kind in {"USERNAME", "DOMAIN"}:
        return value.strip().lstrip("@").rstrip("/").casefold()
    if kind == "URL":
        return value.rstrip("/").casefold()
    return " ".join(value.casefold().split())

def calculate_privacy_score(findings) -> tuple[int, str]:
    if not findings:
        return 100, "Nenhuma exposição registrada. A pontuação começa em 100 quando não há achados."
    active = [f for f in findings if f.status not in {"REMOVED", "FALSE_POSITIVE"}]
    penalty = 0
    for finding in active:
        penalty += {"CRITICAL": 18, "HIGH": 10, "MEDIUM": 5, "LOW": 2}.get(finding.risk, 3)
        if finding.status == "PERSISTENT":
            penalty += 2
    removed_bonus = min(18, sum(1 for f in findings if f.status == "REMOVED") * 2)
    score = max(0, min(100, 100 - penalty + removed_bonus))
    explanation = f"{len(active)} exposição(ões) ativa(s) geram uma penalidade de {penalty} pontos; remoções confirmadas recuperam {removed_bonus} pontos."
    return score, explanation

def risk_summary(findings):
    counts = Counter(f.risk for f in findings)
    return {key: counts.get(key, 0) for key in ["CRITICAL", "HIGH", "MEDIUM", "LOW"]}
