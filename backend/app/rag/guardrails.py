from __future__ import annotations

import re

# Groups of four, or a bare 13–19 digit run. Order numbers look like HD-10482, so they stay.
_CARD = re.compile(r"\b(?:\d{4}[ -]){3}\d{1,4}\b|\b\d{13,19}\b")
_SSN = re.compile(r"\b\d{3}-\d{2}-\d{4}\b")


def redact(text: str) -> tuple[str, bool]:
    """Return the text with card numbers and SSNs replaced, and whether anything changed."""
    cleaned = _SSN.sub("[redacted]", text)
    cleaned = _CARD.sub("[redacted card]", cleaned)
    return cleaned, cleaned != text
