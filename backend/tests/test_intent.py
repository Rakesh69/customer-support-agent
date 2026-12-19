from app.rag.intent import classify


def test_return_is_a_refund():
    intent = classify("Can I return the Ridge Parka?")
    assert intent.name == "refund"
    assert not intent.wants_human
    assert not intent.heated


def test_shipping_policy_is_not_an_order_lookup():
    # "ship" alone is a help-center question. Tracking language is the order lookup.
    intent = classify("Do you ship to Canada?")
    assert intent.name == "product"


def test_where_is_my_order_is_shipping():
    assert classify("Where is my order?").name == "shipping"


def test_order_number_is_an_order_question():
    assert classify("Where is HD-10490?").name == "order"


def test_person_and_heat():
    intent = classify("This is unacceptable. I want a real person.")
    assert intent.wants_human
    assert intent.heated
