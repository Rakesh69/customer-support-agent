from app.rag.answers import Hit, NOT_IN_CENTER, compose


def _hit(text: str) -> Hit:
    return Hit(number=1, title="Shipping", kind="policy", text=text, score=0.4)


def test_quotes_the_sentence_that_shares_words():
    hit = _hit("We ship to Canada in 8 to 14 days, and duties are not included.")
    draft = compose("Do you ship to Canada?", [hit], None, False)
    assert "Canada" in draft.text
    assert "[1]" in draft.text
    assert draft.confident
    assert draft.sources == [hit]


def test_order_note_stands_alone_when_the_lookup_failed():
    draft = compose("HD-99999", [], "I couldn't find that order number.", True)
    assert draft.text == "I couldn't find that order number."
    assert draft.sources == []
    assert draft.confident


def test_unknown_question_is_refused():
    hit = _hit("Support is open weekdays from 9am to 6pm Eastern.")
    draft = compose("Do you sell espresso machines?", [hit], None, False)
    assert draft.text == NOT_IN_CENTER
    assert not draft.confident
