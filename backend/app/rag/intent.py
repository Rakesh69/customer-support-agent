from __future__ import annotations

import re
from dataclasses import dataclass

ORDER_RE = re.compile(r"\bHD-\d{4,6}\b", re.I)

_PERSON = (
    "real person",
    "human agent",
    "talk to someone",
    "talk to a person",
    "speak to someone",
    "speak to a person",
    "customer service",
    "actual person",
)
_HEATED = ("furious", "scam", "lawyer", "chargeback", "unacceptable", "ridiculous", "garbage")


@dataclass(frozen=True)
class Intent:
    name: str
    wants_human: bool
    heated: bool


def _has(text: str, *words: str) -> bool:
    return any(re.search(rf"\b{re.escape(word)}\b", text) for word in words)


def classify(text: str) -> Intent:
    low = text.lower()
    wants = any(phrase in low for phrase in _PERSON)
    hits = [word for word in _HEATED if word in low]
    heated = bool(hits)

    if _has(low, "refund", "return") or "money back" in low or "send it back" in low:
        name = "refund"
    elif _has(low, "cancel", "cancellation"):
        name = "cancel"
    elif (
        "where is my order" in low
        or "where's my order" in low
        or _has(low, "tracking")
        or "track my" in low
        or "on the way" in low
        or "hasn't arrived" in low
        or "not arrived" in low
    ):
        name = "shipping"
    elif ORDER_RE.search(text) or "my order" in low:
        name = "order"
    else:
        name = "product"
    return Intent(name, wants, heated)
