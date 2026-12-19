from __future__ import annotations

import re

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.models import Article, Passage
from app.rag.answers import Hit
from app.rag.embeddings import embed_query

_WORDS = re.compile(r"[A-Za-z0-9]{2,}")


def _ts_text(question: str) -> str:
    return " ".join(_WORDS.findall(question)[:24])


def retrieve(db: Session, question: str, settings: Settings) -> list[Hit]:
    """Cosine neighbors mixed with full-text rank.

    Keyword ranks are scaled against the best hit in this search, then blended
    62% dense / 38% sparse. A passage that shares the customer's words survives
    even when the hashing embedder is lukewarm.
    """
    vector = embed_query(question, settings)
    distance = Passage.embedding.cosine_distance(vector)
    ts_text = _ts_text(question)
    tsq = func.websearch_to_tsquery("english", ts_text) if ts_text else None
    sparse = func.coalesce(func.ts_rank_cd(Passage.search_vector, tsq), 0.0) if tsq is not None else None

    columns = [Passage, Article, distance]
    if sparse is not None:
        columns.append(sparse)
    base = (
        select(*columns)
        .join(Article, Article.id == Passage.article_id)
        .where(Article.published.is_(True))
    )

    found: dict[int, tuple[Passage, Article, float, float]] = {}

    def _take(rows: list) -> None:
        for row in rows:
            passage = row[0]
            article = row[1]
            dense = 1 - float(row[2])
            rank = float(row[3]) if sparse is not None else 0.0
            found[passage.id] = (passage, article, dense, rank)

    _take(list(db.execute(base.order_by(distance).limit(8)).all()))
    if sparse is not None:
        _take(list(db.execute(base.order_by(sparse.desc()).limit(8)).all()))

    if not found:
        return []

    max_sparse = max(item[3] for item in found.values()) or 1.0
    ranked: list[tuple[float, Passage, Article]] = []
    for passage, article, dense, rank in found.values():
        blend = 0.62 * dense + 0.38 * (rank / max_sparse)
        if blend < settings.min_similarity:
            continue
        ranked.append((blend, passage, article))
    ranked.sort(key=lambda item: item[0], reverse=True)

    hits: list[Hit] = []
    for score, passage, article in ranked[: settings.retrieval_top_k]:
        hits.append(
            Hit(
                number=len(hits) + 1,
                title=article.title,
                kind=article.kind,
                text=passage.body,
                score=score,
            )
        )
    return hits
