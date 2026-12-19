from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import current_user
from app.core.config import get_settings
from app.core.database import get_db
from app.core.errors import NotFoundError
from app.models import Article, User
from app.schemas.io import ArticleIn, ArticleOut, ArticlePatch, SampleOut, TicketIn
from app.services.knowledge import create_article, remove_article, update_article
from app.services.sample import load_sample

router = APIRouter(tags=["knowledge"])


def _article(db: Session, article_id: int) -> Article:
    article = db.get(Article, article_id)
    if article is None:
        raise NotFoundError("That article doesn't exist.")
    return article


@router.get("/articles", response_model=list[ArticleOut])
def list_articles(
    db: Session = Depends(get_db),
    _: Annotated[User, Depends(current_user)] = None,  # type: ignore[assignment]
) -> list[Article]:
    return list(db.scalars(select(Article).order_by(Article.updated_at.desc(), Article.id.desc())).all())


@router.post("/articles", response_model=ArticleOut, status_code=201)
def add_article(
    payload: ArticleIn,
    db: Session = Depends(get_db),
    _: Annotated[User, Depends(current_user)] = None,  # type: ignore[assignment]
) -> Article:
    return create_article(
        db,
        title=payload.title,
        body=payload.body,
        kind=payload.kind,
        product=payload.product,
        published=payload.published,
        settings=get_settings(),
    )


@router.post("/tickets/import", response_model=ArticleOut, status_code=201)
def import_ticket(
    payload: TicketIn,
    db: Session = Depends(get_db),
    _: Annotated[User, Depends(current_user)] = None,  # type: ignore[assignment]
) -> Article:
    return create_article(
        db,
        title=payload.title,
        body=payload.body,
        kind="ticket",
        product=payload.product,
        published=True,
        settings=get_settings(),
    )


@router.post("/sample", response_model=SampleOut, status_code=201)
def sample(
    db: Session = Depends(get_db),
    _: Annotated[User, Depends(current_user)] = None,  # type: ignore[assignment]
) -> SampleOut:
    return SampleOut.model_validate(load_sample(db, get_settings()))


@router.get("/articles/{article_id}", response_model=ArticleOut)
def read_article(
    article_id: int,
    db: Session = Depends(get_db),
    _: Annotated[User, Depends(current_user)] = None,  # type: ignore[assignment]
) -> Article:
    return _article(db, article_id)


@router.patch("/articles/{article_id}", response_model=ArticleOut)
def patch_article(
    article_id: int,
    payload: ArticlePatch,
    db: Session = Depends(get_db),
    _: Annotated[User, Depends(current_user)] = None,  # type: ignore[assignment]
) -> Article:
    return update_article(
        db,
        _article(db, article_id),
        title=payload.title,
        body=payload.body,
        kind=payload.kind,
        product=payload.product,
        product_set="product" in payload.model_fields_set,
        published=payload.published,
        settings=get_settings(),
    )


@router.delete("/articles/{article_id}", status_code=204)
def delete_article(
    article_id: int,
    db: Session = Depends(get_db),
    _: Annotated[User, Depends(current_user)] = None,  # type: ignore[assignment]
) -> None:
    remove_article(db, _article(db, article_id))
