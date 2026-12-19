from __future__ import annotations

from sqlalchemy import delete
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.models import Passage
from app.models.kb import Article
from app.rag.chunking import chunk_article
from app.rag.embeddings import embed_documents


def reindex_article(db: Session, article: Article, settings: Settings) -> None:
    db.execute(delete(Passage).where(Passage.article_id == article.id))
    chunks = chunk_article(article.title, article.body, settings)
    vectors = embed_documents(chunks, settings)
    for ordinal, (body, vector) in enumerate(zip(chunks, vectors, strict=True)):
        db.add(Passage(article_id=article.id, ordinal=ordinal, body=body, embedding=vector))
    db.commit()
