from __future__ import annotations

from dataclasses import dataclass

from app.core.config import Settings
from app.core.errors import ConfigurationError, ProviderError
from app.rag.text import sentences, tokens

NOT_IN_CENTER = "I don't have that in the Halden help center."
EMPTY_CENTER = "The help center isn't loaded yet, so I can't answer from it."
HANDOFF_LINE = "I've put this thread in the queue. Someone on the desk will pick it up."


@dataclass
class Hit:
    number: int
    title: str
    kind: str
    text: str
    score: float


@dataclass
class Draft:
    text: str
    sources: list[Hit]
    confident: bool


def _excerpt(text: str) -> str:
    flat = " ".join(text.split())
    if len(flat) <= 220:
        return flat
    return flat[:217].rstrip() + "..."


def source_payload(hits: list[Hit]) -> list[dict[str, str]]:
    payload = []
    seen: set[str] = set()
    for hit in hits:
        if hit.title in seen:
            continue
        seen.add(hit.title)
        payload.append({"title": hit.title, "kind": hit.kind, "excerpt": _excerpt(hit.text)})
    return payload


def extractive_answer(question: str, hits: list[Hit]) -> Draft:
    # Word overlap only. "price" will not hit a sentence that says "cost".
    terms = set(tokens(question))
    ranked: list[tuple[int, Hit, str]] = []
    for hit in hits:
        for sentence in sentences(hit.text):
            overlap = len(terms & set(tokens(sentence)))
            ranked.append((overlap, hit, sentence))
    ranked.sort(key=lambda item: item[0], reverse=True)
    if not ranked or ranked[0][0] == 0:
        return Draft("", [], False)

    picked: list[tuple[Hit, str]] = []
    seen: set[str] = set()
    for overlap, hit, sentence in ranked:
        if overlap == 0 or len(picked) == 2:
            break
        if sentence in seen:
            continue
        seen.add(sentence)
        picked.append((hit, sentence))

    text = " ".join(f"{sentence} [{hit.number}]" for hit, sentence in picked)
    sources: list[Hit] = []
    for hit, _sentence in picked:
        if hit not in sources:
            sources.append(hit)
    return Draft(text, sources, True)


def compose(question: str, hits: list[Hit], preface: str | None, preface_only: bool) -> Draft:
    if preface and preface_only:
        return Draft(preface, [], True)
    quoted = extractive_answer(question, hits)
    parts: list[str] = []
    if preface:
        parts.append(preface)
    if quoted.text:
        parts.append(quoted.text)
    if not parts:
        return Draft(NOT_IN_CENTER, [], False)
    return Draft(" ".join(parts), quoted.sources, True)


def _prompt(question: str, hits: list[Hit], preface: str | None) -> str:
    blocks = []
    for hit in hits:
        blocks.append(f"[{hit.number}] {hit.title} ({hit.kind})\n{hit.text}")
    context = "\n\n".join(blocks) if blocks else "(no passages)"
    record = preface or "(no order was looked up)"
    return (
        "You are the Halden Outfitters support assistant. "
        "The order record is factual. Use it when it answers the question. "
        "Policy and product claims must come from the passages. "
        "If a passage does not support a rule, do not invent one. "
        "Cite a passage as [1] or [2] when you use it. "
        "If nothing here answers the question, say you don't have it in the help center. "
        "Stay under 130 words.\n\n"
        f"Order record:\n{record}\n\n"
        f"Passages:\n{context}\n\n"
        f"Question: {question}"
    )


def llm_answer(question: str, hits: list[Hit], preface: str | None, settings: Settings) -> Draft:
    if not settings.openai_api_key:
        raise ConfigurationError("OPENAI_API_KEY is not set.")
    from langchain_core.messages import HumanMessage
    from langchain_openai import ChatOpenAI

    model = ChatOpenAI(
        model=settings.openai_chat_model,
        api_key=settings.openai_api_key,
        temperature=0,
        timeout=settings.llm_timeout_seconds,
    )
    try:
        reply = model.invoke([HumanMessage(content=_prompt(question, hits, preface))])
    except Exception as exc:
        raise ProviderError("The model didn't return an answer.") from exc
    text = str(reply.content).strip() or NOT_IN_CENTER
    return Draft(text, hits, True)


def draft_answer(
    question: str,
    hits: list[Hit],
    preface: str | None,
    preface_only: bool,
    settings: Settings,
) -> Draft:
    # A missing or mismatched order is already the whole answer. Don't ask a model to improvise.
    if preface_only or settings.llm_provider == "demo":
        return compose(question, hits, preface, preface_only)
    if not hits and not preface:
        return Draft(NOT_IN_CENTER, [], False)
    return llm_answer(question, hits, preface, settings)
