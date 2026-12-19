from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.errors import ValidationFailed
from app.models import Article
from app.services.indexing import reindex_article

KINDS = {"faq", "policy", "doc", "ticket"}


def _clean(
    title: str,
    body: str,
    kind: str,
    product: str | None,
) -> tuple[str, str, str, str | None]:
    title = " ".join(title.split())
    body = body.strip()
    product = " ".join(product.split()) if product else None
    if product == "":
        product = None
    if kind not in KINDS:
        raise ValidationFailed("Kind should be faq, policy, doc, or ticket.")
    if not 3 <= len(title) <= 160:
        raise ValidationFailed("Title should be 3–160 characters.")
    if not 20 <= len(body) <= 20_000:
        raise ValidationFailed("Body should be 20–20000 characters.")
    if product is not None and len(product) > 80:
        raise ValidationFailed("Product name should be 80 characters or fewer.")
    return title, body, kind, product


def create_article(
    db: Session,
    *,
    title: str,
    body: str,
    kind: str,
    product: str | None,
    published: bool,
    settings: Settings,
) -> Article:
    title, body, kind, product = _clean(title, body, kind, product)
    article = Article(
        title=title,
        body=body,
        kind=kind,
        product=product,
        published=published,
        updated_at=datetime.now(UTC),
    )
    db.add(article)
    db.commit()
    db.refresh(article)
    reindex_article(db, article, settings)
    return article


def update_article(
    db: Session,
    article: Article,
    *,
    title: str | None,
    body: str | None,
    kind: str | None,
    product: str | None,
    product_set: bool,
    published: bool | None,
    settings: Settings,
) -> Article:
    next_title = title if title is not None else article.title
    next_body = body if body is not None else article.body
    next_kind = kind if kind is not None else article.kind
    next_product = product if product_set else article.product
    next_title, next_body, next_kind, next_product = _clean(next_title, next_body, next_kind, next_product)
    changed = (
        next_body != article.body
        or next_title != article.title
        or next_kind != article.kind
        or next_product != article.product
    )
    article.title = next_title
    article.body = next_body
    article.kind = next_kind
    article.product = next_product
    if published is not None:
        article.published = published
    article.updated_at = datetime.now(UTC)
    db.commit()
    db.refresh(article)
    if changed:
        reindex_article(db, article, settings)
    return article


def remove_article(db: Session, article: Article) -> None:
    db.delete(article)
    db.commit()
