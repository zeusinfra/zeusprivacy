from collections import Counter

RISK_WEIGHTS = {
    "PHONE": 15,
    "EMAIL": 10,
    "ADDRESS": 30,
    "DOCUMENT_REFERENCE": 50,
    "BREACH": 70,
    "FINANCIAL": 80,
    "PROFILE": 12,
    "SOCIAL_ACTIVITY": 10,
}


def risk_level(score: int) -> str:
    if score >= 81: return "CRITICAL"
    if score >= 61: return "VERY_HIGH"
    if score >= 41: return "HIGH"
    if score >= 21: return "MODERATE"
    return "LOW"


def calculate_risk(findings, identities=None):
    score = 0
    reasons = []
    kinds = set()
    for finding in findings:
        kind = (finding.category or "OTHER").upper()
        kinds.add(kind)
        weight = RISK_WEIGHTS.get(kind, 5)
        if finding.status in {"REMOVED", "FALSE_POSITIVE", "ARCHIVED"}:
            weight = 0
        elif finding.status == "PERSISTENT":
            weight += 10
        score += weight
        if weight:
            reasons.append(f"+{weight} {kind.lower()}")
    if len(kinds & {"PHONE", "EMAIL", "ADDRESS", "BREACH"}) >= 2:
        score += 20
        reasons.append("+20 múltiplos tipos correlacionados")
    score = min(100, score)
    return {"score": score, "level": risk_level(score), "explanation": "; ".join(reasons) or "Nenhum fator de risco ativo."}


def attack_surface(findings):
    buckets = {"IDENTITY": 0, "CONTACT": 0, "LOCATION": 0, "SOCIAL": 0, "BREACH": 0, "CONTENT": 0, "ACCOUNTS": 0}
    mapping = {"NAME": "IDENTITY", "USERNAME": "IDENTITY", "EMAIL": "CONTACT", "PHONE": "CONTACT", "ADDRESS": "LOCATION", "BREACH": "BREACH", "PROFILE": "SOCIAL", "SOCIAL_ACTIVITY": "SOCIAL", "POST": "CONTENT", "COMMENT": "CONTENT", "VIDEO": "CONTENT", "ACCOUNT": "ACCOUNTS"}
    for finding in findings:
        bucket = mapping.get((finding.category or "OTHER").upper(), "CONTENT")
        if finding.status not in {"REMOVED", "FALSE_POSITIVE", "ARCHIVED"}:
            buckets[bucket] += 1
    return buckets
