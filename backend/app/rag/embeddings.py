from __future__ import annotations

import hashlib
import math

from app.core.config import Settings
from app.core.errors import ConfigurationError, ProviderError
from app.rag.text import tokens


def hashing_embed(text: str, dimensions: int) -> list[float]:
    vector = [0.0] * dimensions
    for token in tokens(text):
        digest = hashlib.sha256(token.encode()).digest()
        slot = int.from_bytes(digest[:4], "big") % dimensions
        sign = 1.0 if digest[4] % 2 == 0 else -1.0
        vector[slot] += sign
    norm = math.sqrt(sum(value * value for value in vector)) or 1.0
    return [value / norm for value in vector]


def _openai(settings: Settings):
    if not settings.openai_api_key:
        raise ConfigurationError("OPENAI_API_KEY is not set.")
    from langchain_openai import OpenAIEmbeddings

    extra: dict = {}
    if "embedding-3" in settings.openai_embedding_model:
        extra["dimensions"] = settings.embedding_dimensions
    return OpenAIEmbeddings(
        model=settings.openai_embedding_model,
        api_key=settings.openai_api_key,
        timeout=settings.llm_timeout_seconds,
        **extra,
    )


def embed_documents(texts: list[str], settings: Settings) -> list[list[float]]:
    if not texts:
        return []
    if settings.embedding_provider == "demo":
        return [hashing_embed(text, settings.embedding_dimensions) for text in texts]
    try:
        return _openai(settings).embed_documents(texts)
    except ConfigurationError:
        raise
    except Exception as exc:
        raise ProviderError("The embedding request failed.") from exc


def embed_query(text: str, settings: Settings) -> list[float]:
    if settings.embedding_provider == "demo":
        return hashing_embed(text, settings.embedding_dimensions)
    try:
        return _openai(settings).embed_query(text)
    except ConfigurationError:
        raise
    except Exception as exc:
        raise ProviderError("The embedding request failed.") from exc
