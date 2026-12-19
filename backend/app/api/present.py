from __future__ import annotations

from datetime import UTC, datetime

from app.models import Conversation, Message, Order
from app.rag.orders import judge
from app.schemas.io import (
    ConversationOut,
    HelpOut,
    InboxRow,
    ItemOut,
    MessageOut,
    OrderOut,
    SourceOut,
)
from app.services.desk import view_of


def _source(item: dict) -> SourceOut:
    source = SourceOut.model_validate(item)
    # The chunk keeps the title for search. The bubble already prints the title.
    lead = f"{source.title}."
    if source.excerpt.startswith(lead):
        source.excerpt = source.excerpt[len(lead) :].strip()
    return source


def message_out(message: Message) -> MessageOut:
    sources = [_source(item) for item in message.sources] if message.sources else None
    return MessageOut(
        id=message.id,
        role=message.role,
        body=message.body,
        sources=sources,
        created_at=message.created_at,
    )


def order_out(order: Order) -> OrderOut:
    code, note = judge(view_of(order), datetime.now(UTC))
    customer = order.customer
    return OrderOut(
        id=order.id,
        number=order.number,
        status=order.status,
        placed_at=order.placed_at,
        delivered_at=order.delivered_at,
        total_cents=order.total_cents,
        city=order.city,
        region=order.region,
        tracking=order.tracking,
        customer_name=customer.name if customer is not None else "",
        customer_email=customer.email if customer is not None else "",
        items=[
            ItemOut(
                name=item.name,
                sku=item.sku,
                qty=item.qty,
                unit_cents=item.unit_cents,
                final_sale=item.final_sale,
            )
            for item in order.items
        ],
        eligibility=code,
        eligibility_note=note,
    )


def help_out(conversation: Conversation) -> HelpOut:
    return HelpOut(
        token=conversation.token,
        status=conversation.status,
        intent=conversation.intent,
        messages=[
            message_out(message) for message in conversation.messages if message.role != "private"
        ],
    )


def conversation_out(conversation: Conversation) -> ConversationOut:
    customer = conversation.customer
    orders = sorted(customer.orders, key=lambda order: order.placed_at, reverse=True)
    return ConversationOut(
        id=conversation.id,
        status=conversation.status,
        intent=conversation.intent,
        customer_name=customer.name,
        customer_email=customer.email,
        assignee_name=conversation.assignee.name if conversation.assignee else None,
        messages=[message_out(message) for message in conversation.messages],
        orders=[order_out(order) for order in orders],
        updated_at=conversation.updated_at,
    )


def inbox_row(conversation: Conversation) -> InboxRow:
    last = next(
        (message for message in reversed(conversation.messages) if message.role in {"customer", "bot", "agent"}),
        conversation.messages[-1] if conversation.messages else None,
    )
    preview = " ".join(last.body.split()) if last else ""
    if len(preview) > 140:
        preview = preview[:137].rstrip() + "..."
    return InboxRow(
        id=conversation.id,
        status=conversation.status,
        intent=conversation.intent,
        customer_name=conversation.customer.name,
        customer_email=conversation.customer.email,
        preview=preview,
        updated_at=conversation.updated_at,
        assignee_name=conversation.assignee.name if conversation.assignee else None,
    )
