from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta

WINDOW = timedelta(days=30)

MISSING = "I couldn't find that order number. Halden numbers look like HD-10482."
WRONG_EMAIL = (
    "That order isn't on this email. Use the address from checkout, or ask a person to look it up."
)
AMBIGUOUS = "There's more than one order on this email. Send the number you mean, like HD-10482."


@dataclass(frozen=True)
class ItemView:
    name: str
    final_sale: bool


@dataclass(frozen=True)
class OrderView:
    number: str
    status: str
    delivered_at: datetime | None
    city: str
    region: str
    tracking: str | None
    items: tuple[ItemView, ...]


def _names(order: OrderView) -> str:
    labels = [item.name for item in order.items] or ["item"]
    if len(labels) == 1:
        return f"The {labels[0]}"
    if len(labels) == 2:
        return f"The {labels[0]} and the {labels[1]}"
    head = ", ".join(labels[:-1])
    return f"The {head}, and the {labels[-1]}"


def judge(order: OrderView, now: datetime) -> tuple[str, str]:
    """Refund / cancel decision from the order, not from a model.

    Codes: refund, cancel, wait, final_sale, closed.
    """
    names = _names(order)
    if order.status == "refunded":
        return "closed", f"{order.number} was already refunded."
    if order.status == "cancelled":
        return "closed", f"{order.number} is already cancelled."
    if order.status == "placed":
        return (
            "cancel",
            f"{order.number} hasn't shipped, so it can still be cancelled. "
            "The hold drops off the card in 3 to 5 business days.",
        )
    if order.status == "shipped":
        track = f" Tracking number {order.tracking}." if order.tracking else ""
        return (
            "wait",
            f"{order.number} is on the way to {order.city}, {order.region}.{track} "
            "It can't be cancelled now. A return can start once it is delivered, unless the item is final sale.",
        )

    final = [item for item in order.items if item.final_sale]
    if final and len(final) == len(order.items):
        return "final_sale", f"{names} on {order.number} is final sale, so it can't be refunded."
    if final:
        only_final = OrderView(
            order.number,
            order.status,
            order.delivered_at,
            order.city,
            order.region,
            order.tracking,
            tuple(final),
        )
        return (
            "final_sale",
            f"{_names(only_final)} on {order.number} is final sale. "
            "Anything else on the order can be refunded inside 30 days if it is unworn and the tags are on.",
        )
    if order.delivered_at is not None and now - order.delivered_at > WINDOW:
        return "closed", f"{order.number} was delivered more than 30 days ago, so the return window is closed."
    if order.status != "delivered":
        return "closed", f"{order.number} is {order.status}."
    return (
        "refund",
        f"{names} on {order.number} was delivered inside 30 days and is not final sale. "
        "A refund is available if it is unworn and the tags are still on.",
    )


def status_sentence(order: OrderView) -> str:
    names = _names(order)
    place = f"{order.city}, {order.region}"
    if order.status == "shipped":
        track = f" Tracking number {order.tracking}." if order.tracking else ""
        return f"{names} on {order.number} shipped to {place} and is still with the carrier.{track}"
    if order.status == "delivered":
        return f"{names} on {order.number} was delivered to {place}."
    if order.status == "placed":
        return f"{names} on {order.number} is placed and has not shipped yet."
    if order.status == "cancelled":
        return f"{order.number} is cancelled."
    if order.status == "refunded":
        return f"{order.number} was refunded."
    return f"{order.number} is {order.status}."


def chat_line(order: OrderView, intent: str, now: datetime) -> str:
    if intent in ("refund", "cancel"):
        return judge(order, now)[1]
    return status_sentence(order)
