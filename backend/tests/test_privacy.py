from app.services.privacy import calculate_privacy_score, normalize_identifier


def test_phone_normalization_equivalence():
    assert normalize_identifier("PHONE", "(11) 99999-8888") == "11999998888"
    assert normalize_identifier("PHONE", "+55 11 99999-8888") == "5511999998888"


def test_email_is_case_insensitive():
    assert normalize_identifier("EMAIL", "Ana@Example.com") == "ana@example.com"


def test_privacy_score_improves_after_removal():
    class F:
        def __init__(self, risk, status): self.risk, self.status = risk, status
    before, _ = calculate_privacy_score([F("HIGH", "NEW"), F("CRITICAL", "NEW")])
    after, _ = calculate_privacy_score([F("HIGH", "REMOVED"), F("CRITICAL", "REMOVED")])
    assert after > before
