from __future__ import annotations

import secrets
from datetime import UTC, datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.core.config import Settings
from app.core.errors import NotFoundError, ValidationFailed
from app.models import Article, Conversation, Customer, Handoff, Message, Order, User
from app.rag.answers import EMPTY_CENTER, HANDOFF_LINE, Draft, draft_answer, source_payload
from app.rag.guardrails import redact
from app.rag.intent import ORDER_RE, Intent, classify
from app.rag.orders import AMBIGUOUS, MISSING, WRONG_EMAIL, ItemView, OrderView, chat_line
from app.rag.retrieve import retrieve

OPEN_STATUSES = {"open", "all", "bot", "waiting", "human", "closed"}


def view_of(order: Order) -> OrderView:
    return OrderView(
        number=order.number,
        status=order.status,
        delivered_at=order.delivered_at,
        city=order.city,
        region=order.region,
        tracking=order.tracking,
        items=tuple(ItemView(name=item.name, final_sale=item.final_sale) for item in order.items),
    )


def load_conversation(db: Session, conversation_id: int) -> Conversation:
    conversation = db.scalar(
        select(Conversation)
        .where(Conversation.id == conversation_id)
        .options(
            selectinload(Conversation.messages),
            selectinload(Conversation.assignee),
            selectinload(Conversation.handoffs),
            selectinload(Conversation.customer)
            .selectinload(Customer.orders)
            .selectinload(Order.items),
        )
    )
    if conversation is None:
        raise NotFoundError("That thread doesn't exist.")
    return conversation


def _saved(db: Session, conversation_id: int) -> Conversation:
    # expire_on_commit is off, and new messages are added beside the relationship,
    # so the identity map would keep the old thread unless we drop it.
    db.commit()
    db.expire_all()
    return load_conversation(db, conversation_id)


def load_by_token(db: Session, token: str) -> Conversation:
    conversation = db.scalar(select(Conversation).where(Conversation.token == token))
    if conversation is None:
        raise NotFoundError("That thread doesn't exist. Start a new one.")
    return load_conversation(db, conversation.id)


def list_conversations(db: Session, status: str) -> list[Conversation]:
    if status not in OPEN_STATUSES:
        status = "open"
    stmt = (
        select(Conversation)
        .options(
            selectinload(Conversation.messages),
            selectinload(Conversation.customer),
            selectinload(Conversation.assignee),
        )
        .order_by(Conversation.updated_at.desc())
        .limit(100)
    )
    if status == "open":
        stmt = stmt.where(Conversation.status != "closed")
    elif status != "all":
        stmt = stmt.where(Conversation.status == status)
    return list(db.scalars(stmt).all())


def counts(db: Session) -> dict[str, int]:
    def _status(name: str) -> int:
        value = db.scalar(
            select(func.count()).select_from(Conversation).where(Conversation.status == name)
        )
        return int(value or 0)

    articles = db.scalar(select(func.count()).select_from(Article))
    orders = db.scalar(select(func.count()).select_from(Order))
    return {
        "waiting": _status("waiting"),
        "bot": _status("bot"),
        "human": _status("human"),
        "closed": _status("closed"),
        "articles": int(articles or 0),
        "orders": int(orders or 0),
    }


def _customer(db: Session, name: str, email: str) -> Customer:
    cleaned_name = " ".join(name.split())
    cleaned_email = email.strip().lower()
    if not cleaned_name or len(cleaned_name) > 80:
        raise ValidationFailed("Name should be 1–80 characters.")
    found = db.scalar(select(Customer).where(Customer.email == cleaned_email))
    if found is not None:
        return found
    found = Customer(name=cleaned_name, email=cleaned_email)
    db.add(found)
    db.flush()
    return found


def _orders_for(db: Session, customer_id: int) -> list[Order]:
    return list(
        db.scalars(
            select(Order)
            .where(Order.customer_id == customer_id)
            .options(selectinload(Order.items))
            .order_by(Order.placed_at.desc())
        ).all()
    )


def _preface(db: Session, text: str, customer: Customer, intent: str) -> tuple[str | None, bool]:
    match = ORDER_RE.search(text)
    now = datetime.now(UTC)
    if match:
        order = db.scalar(
            select(Order)
            .where(Order.number == match.group().upper())
            .options(selectinload(Order.items))
        )
        if order is None:
            return MISSING, True
        if order.customer_id != customer.id:
            return WRONG_EMAIL, True
        return chat_line(view_of(order), intent, now), False

    if intent not in {"refund", "cancel", "shipping", "order"}:
        return None, False
    orders = _orders_for(db, customer.id)
    if len(orders) == 1:
        return chat_line(view_of(orders[0]), intent, now), False
    if len(orders) > 1:
        return AMBIGUOUS, True
    return None, False


def _draft_for(db: Session, conversation: Conversation, text: str, settings: Settings) -> tuple[Draft, Intent]:
    intent = classify(text)
    published = db.scalar(
        select(func.count()).select_from(Article).where(Article.published.is_(True))
    )
    if not published:
        return Draft(EMPTY_CENTER, [], False), intent
    preface, only = _preface(db, text, conversation.customer, intent.name)
    hits = [] if only else retrieve(db, text, settings)
    return draft_answer(text, hits, preface, only, settings), intent


def _queue(db: Session, conversation: Conversation, reason: str) -> None:
    if conversation.status == "closed":
        raise ValidationFailed("This thread is closed.")
    if conversation.status in ("waiting", "human"):
        return
    conversation.status = "waiting"
    db.add(Handoff(conversation_id=conversation.id, reason=reason))


def _accept_open_handoffs(db: Session, conversation: Conversation, user: User) -> None:
    # handoffs may not be loaded
    rows = db.scalars(select(Handoff).where(Handoff.conversation_id == conversation.id)).all()
    now = datetime.now(UTC)
    for handoff in rows:
        if handoff.accepted_at is None:
            handoff.accepted_at = now
            handoff.accepted_by = user.id


def customer_turn(
    db: Session,
    *,
    token: str | None,
    name: str | None,
    email: str | None,
    message: str,
    settings: Settings,
) -> Conversation:
    raw = " ".join(message.split())
    if not raw:
        raise ValidationFailed("Type a message first.")
    if len(raw) > 2000:
        raise ValidationFailed("Keep the message under 2000 characters.")
    text, _changed = redact(raw)

    if token:
        conversation = load_by_token(db, token)
    else:
        if not name or not email:
            raise ValidationFailed("Name and email are required to start a thread.")
        customer = _customer(db, name, email)
        conversation = Conversation(
            token=secrets.token_urlsafe(18),
            customer=customer,
            status="bot",
            updated_at=datetime.now(UTC),
        )
        db.add(conversation)
        db.flush()

    if conversation.status == "closed":
        raise ValidationFailed("This thread is closed. Start a new one.")

    conversation.updated_at = datetime.now(UTC)
    db.add(Message(conversation_id=conversation.id, role="customer", body=text))

    if conversation.status in ("waiting", "human"):
        conversation.intent = classify(text).name
        return _saved(db, conversation.id)

    draft, intent = _draft_for(db, conversation, text, settings)
    conversation.intent = intent.name
    body = draft.text
    if intent.wants_human or intent.heated:
        if HANDOFF_LINE not in body:
            body = f"{body} {HANDOFF_LINE}".strip()
        _queue(db, conversation, "heated" if intent.heated else "customer_asked")

    db.add(
        Message(
            conversation_id=conversation.id,
            role="bot",
            body=body,
            sources=source_payload(draft.sources) or None,
        )
    )
    return _saved(db, conversation.id)


def request_person(db: Session, token: str) -> Conversation:
    conversation = load_by_token(db, token)
    if conversation.status == "closed":
        raise ValidationFailed("This thread is closed. Start a new one.")
    if conversation.status == "bot":
        _queue(db, conversation, "customer_asked")
        db.add(Message(conversation_id=conversation.id, role="bot", body=HANDOFF_LINE))
    conversation.updated_at = datetime.now(UTC)
    return _saved(db, conversation.id)


def claim(db: Session, conversation: Conversation, user: User) -> Conversation:
    if conversation.status == "closed":
        raise ValidationFailed("This thread is closed.")
    if conversation.status == "human" and conversation.assignee_id == user.id:
        return load_conversation(db, conversation.id)
    conversation.status = "human"
    conversation.assignee_id = user.id
    conversation.updated_at = datetime.now(UTC)
    _accept_open_handoffs(db, conversation, user)
    db.add(Message(conversation_id=conversation.id, role="note", body=f"{user.name} took this thread."))
    return _saved(db, conversation.id)


def agent_reply(db: Session, conversation: Conversation, user: User, body: str) -> Conversation:
    text = " ".join(body.split())
    if not text:
        raise ValidationFailed("Write a reply first.")
    if len(text) > 4000:
        raise ValidationFailed("Keep the reply under 4000 characters.")
    if conversation.status == "closed":
        raise ValidationFailed("This thread is closed.")
    conversation.status = "human"
    if conversation.assignee_id is None:
        conversation.assignee_id = user.id
    conversation.updated_at = datetime.now(UTC)
    _accept_open_handoffs(db, conversation, user)
    db.add(Message(conversation_id=conversation.id, role="agent", body=text))
    return _saved(db, conversation.id)


def add_note(db: Session, conversation: Conversation, user: User, body: str) -> Conversation:
    """A note for the desk. The shopper help page never receives this role."""
    text = " ".join(body.split())
    if not text:
        raise ValidationFailed("Write a note first.")
    if len(text) > 4000:
        raise ValidationFailed("Keep the note under 4000 characters.")
    conversation.updated_at = datetime.now(UTC)
    db.add(Message(conversation_id=conversation.id, role="private", body=f"{user.name}: {text}"))
    return _saved(db, conversation.id)


def close_conversation(db: Session, conversation: Conversation, user: User) -> Conversation:
    if conversation.status != "closed":
        conversation.status = "closed"
        if conversation.assignee_id is None:
            conversation.assignee_id = user.id
        conversation.updated_at = datetime.now(UTC)
        db.add(
            Message(
                conversation_id=conversation.id,
                role="note",
                body="This thread is closed. Start a new one if you still need help.",
            )
        )
        return _saved(db, conversation.id)
    return load_conversation(db, conversation.id)


def suggest(db: Session, conversation: Conversation, settings: Settings) -> Draft:
    last = next((message for message in reversed(conversation.messages) if message.role == "customer"), None)
    if last is None:
        raise ValidationFailed("There's no customer message to answer yet.")
    draft, _intent = _draft_for(db, conversation, last.body, settings)
    return draft
