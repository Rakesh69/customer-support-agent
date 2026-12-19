from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import current_user
from app.api.present import conversation_out, inbox_row
from app.core.config import get_settings
from app.core.database import get_db
from app.models import User
from app.rag.answers import source_payload
from app.schemas.io import ConversationOut, InboxRow, ReplyIn, StatsOut, SuggestOut
from app.services.desk import (
    add_note,
    agent_reply,
    claim,
    close_conversation,
    counts,
    list_conversations,
    load_conversation,
    suggest,
)

router = APIRouter(tags=["inbox"])


@router.get("/stats", response_model=StatsOut)
def stats(
    db: Session = Depends(get_db),
    _: Annotated[User, Depends(current_user)] = None,  # type: ignore[assignment]
) -> StatsOut:
    return StatsOut.model_validate(counts(db))


@router.get("/conversations", response_model=list[InboxRow])
def inbox(
    status: str = "open",
    db: Session = Depends(get_db),
    _: Annotated[User, Depends(current_user)] = None,  # type: ignore[assignment]
) -> list[InboxRow]:
    return [inbox_row(row) for row in list_conversations(db, status)]


@router.get("/conversations/{conversation_id}", response_model=ConversationOut)
def read_conversation(
    conversation_id: int,
    db: Session = Depends(get_db),
    _: Annotated[User, Depends(current_user)] = None,  # type: ignore[assignment]
) -> ConversationOut:
    return conversation_out(load_conversation(db, conversation_id))


@router.post("/conversations/{conversation_id}/claim", response_model=ConversationOut)
def claim_conversation(
    conversation_id: int,
    db: Session = Depends(get_db),
    user: Annotated[User, Depends(current_user)] = None,  # type: ignore[assignment]
) -> ConversationOut:
    conversation = load_conversation(db, conversation_id)
    return conversation_out(claim(db, conversation, user))


@router.post("/conversations/{conversation_id}/reply", response_model=ConversationOut)
def reply(
    conversation_id: int,
    payload: ReplyIn,
    db: Session = Depends(get_db),
    user: Annotated[User, Depends(current_user)] = None,  # type: ignore[assignment]
) -> ConversationOut:
    conversation = load_conversation(db, conversation_id)
    return conversation_out(agent_reply(db, conversation, user, payload.body))


@router.post("/conversations/{conversation_id}/note", response_model=ConversationOut)
def note(
    conversation_id: int,
    payload: ReplyIn,
    db: Session = Depends(get_db),
    user: Annotated[User, Depends(current_user)] = None,  # type: ignore[assignment]
) -> ConversationOut:
    conversation = load_conversation(db, conversation_id)
    return conversation_out(add_note(db, conversation, user, payload.body))


@router.post("/conversations/{conversation_id}/close", response_model=ConversationOut)
def close(
    conversation_id: int,
    db: Session = Depends(get_db),
    user: Annotated[User, Depends(current_user)] = None,  # type: ignore[assignment]
) -> ConversationOut:
    conversation = load_conversation(db, conversation_id)
    return conversation_out(close_conversation(db, conversation, user))


@router.post("/conversations/{conversation_id}/suggest", response_model=SuggestOut)
def suggested_reply(
    conversation_id: int,
    db: Session = Depends(get_db),
    _: Annotated[User, Depends(current_user)] = None,  # type: ignore[assignment]
) -> SuggestOut:
    conversation = load_conversation(db, conversation_id)
    draft = suggest(db, conversation, get_settings())
    return SuggestOut(text=draft.text, sources=source_payload(draft.sources))
