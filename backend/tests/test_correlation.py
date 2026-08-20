from types import SimpleNamespace

from app.engines.correlation import build_correlation, explain_finding_confidence


def test_correlation_groups_same_identifier_and_flags_cross_domain():
    identities = [
        SimpleNamespace(id=1, value="alice@example.com"),
        SimpleNamespace(id=2, value="alice_dev"),
    ]
    source_one = SimpleNamespace(name="GitHub", status="ACTIVE", api_available="true")
    source_two = SimpleNamespace(name="YouTube", status="ACTIVE", api_available="true")
    findings = [
        SimpleNamespace(id=11, category="SOCIAL_NETWORK", related_identifier="alice@example.com", identity_id=1, url="https://github.com/alice", title="Alice no GitHub", confidence=0.90, source=source_one, review_decision=None),
        SimpleNamespace(id=12, category="SOCIAL_NETWORK", related_identifier="alice@example.com", identity_id=1, url="https://youtube.com/@alice", title="Alice no YouTube", confidence=0.80, source=source_two, review_decision=None),
        SimpleNamespace(id=13, category="BREACH", related_identifier="alice@example.com", identity_id=1, url="https://haveibeenpwned.com", title="Breach", confidence=0.95, source=source_one, review_decision=None),
        SimpleNamespace(id=14, category="SOCIAL_NETWORK", related_identifier="alice_dev", identity_id=2, url="https://github.com/alice", title="Outro perfil", confidence=0.60, source=source_one, review_decision=None),
    ]

    result = build_correlation(identities, findings)

    assert result["summary"]["findings_considered"] == 3
    assert result["summary"]["breach_findings_excluded"] == 1
    assert result["summary"]["identifier_groups"] == 2
    assert result["summary"]["cross_identifier_domains"] == 1
    first = next(group for group in result["groups"] if "alice@example.com" in group["identifiers"])
    assert first["findings_count"] == 2
    assert first["factors"][1]["observed"] is True
    assert "não confirmam identidade" in first["explanation"]


def test_confidence_explanation_distinguishes_human_confirmation():
    source = SimpleNamespace(name="GitHub", status="ACTIVE", api_available="true")
    finding = SimpleNamespace(identity_id=1, related_identifier="alice_dev", url="https://github.com/alice", title="Perfil", confidence=0.75, review_decision="MINE")
    explanation = explain_finding_confidence(finding, source)

    assert explanation["raw_confidence"] == 0.75
    assert explanation["observed_factor_score"] == 1.0
    assert any(item["key"] == "human_review_mine" and item["observed"] for item in explanation["factors"])
    assert "confirmação da titular" in explanation["review_effect"]
