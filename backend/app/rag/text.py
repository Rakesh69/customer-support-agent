from __future__ import annotations

import re

_WORD = re.compile(r"[a-z0-9]+")
_SENTENCE = re.compile(r"(?<=[.!?])\s+")

STOPWORDS = frozenset(
    """
    a an the of to and or for in on is are was were be with from your our this that
    it as at by do does how what when where who why much many can i we you my
    """.split()
)


def _stem(word: str) -> str:
    # Enough to match "cost" with "costs". Not a real stemmer.
    if len(word) > 4 and word.endswith("s") and not word.endswith("ss"):
        return word[:-1]
    return word


def tokens(text: str) -> list[str]:
    return [_stem(word) for word in _WORD.findall(text.lower()) if word not in STOPWORDS]


def sentences(text: str) -> list[str]:
    parts: list[str] = []
    for line in text.splitlines():
        line = line.strip(" -\t")
        if not line:
            continue
        parts.extend(_SENTENCE.split(line))
    return [part.strip() for part in parts if len(part.strip()) > 25]
