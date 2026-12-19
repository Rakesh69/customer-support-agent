from app.rag.guardrails import redact


def test_redacts_a_card_and_leaves_the_order_number():
    text = "Charge 4242 4242 4242 4242 for HD-10482, card 4242424242424242."
    cleaned, changed = redact(text)
    assert changed
    assert "4242" not in cleaned
    assert "HD-10482" in cleaned
    assert cleaned.count("[redacted card]") == 2


def test_redacts_an_ssn():
    cleaned, changed = redact("ssn 123-45-6789 on the form")
    assert changed
    assert "123-45-6789" not in cleaned
    assert "[redacted]" in cleaned


def test_plain_text_is_unchanged():
    cleaned, changed = redact("Where is HD-10490?")
    assert cleaned == "Where is HD-10490?"
    assert not changed
