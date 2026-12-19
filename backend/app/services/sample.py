from __future__ import annotations

from datetime import UTC, datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.errors import ConflictError
from app.models import Article, Conversation, Customer, Order, OrderItem, Passage
from app.services.desk import customer_turn
from app.services.indexing import reindex_article

# Each fact is its own sentence, and the sentence uses the words a shopper would type.
# The demo answerer matches words, not synonyms: "cost" will not hit "price".
ARTICLES: list[dict[str, str | None]] = [
    {
        "kind": "policy",
        "title": "Refunds and returns",
        "product": None,
        "body": (
            "A refund is available for 30 days after delivery if the item is unworn and the tags are still on. "
            "Final sale items cannot be refunded. "
            "Refunds go back to the original payment and take 5 business days to show. "
            "An exchange is available for a different size of the same item."
        ),
    },
    {
        "kind": "policy",
        "title": "Shipping",
        "product": None,
        "body": (
            "Orders over $75 ship free inside the US. "
            "Ground shipping takes 3 to 5 business days. "
            "Expedited shipping takes 2 business days. "
            "We ship to Canada in 8 to 14 days, and duties are not included. "
            "We do not ship to PO boxes. "
            "Orders placed before 1pm Eastern leave the same day when the item is in stock."
        ),
    },
    {
        "kind": "policy",
        "title": "Cancellations",
        "product": None,
        "body": (
            "You can cancel an order until it is handed to the carrier. "
            "After the order ships, wait for delivery and start a return. "
            "A cancelled order is released back to the card in 3 to 5 business days."
        ),
    },
    {
        "kind": "faq",
        "title": "Where is my order?",
        "product": None,
        "body": (
            "Tracking is emailed when the order ships. "
            "You can also ask here with the order number, which looks like HD-10482. "
            "If tracking has not moved for 4 business days, write to the desk and a trace is opened with the carrier."
        ),
    },
    {
        "kind": "faq",
        "title": "Support hours",
        "product": None,
        "body": (
            "Support is open weekdays from 9am to 6pm Eastern. "
            "Overnight questions are answered from the help center. "
            "A person picks up waiting threads the next morning."
        ),
    },
    {
        "kind": "doc",
        "title": "Ridge Parka",
        "product": "Ridge Parka",
        "body": (
            "The Ridge Parka costs $248. "
            "The shell is recycled nylon. Wash it cold and hang it to dry. Do not iron the baffles. "
            "The zipper warranty on the Ridge Parka is two years from delivery. "
            "The hem cinch is replaceable if you write in with the order number. "
            "The parka is cut roomy for a layer underneath. If you wear a large in most jackets, order a large. "
            "The sleeves run long."
        ),
    },
    {
        "kind": "doc",
        "title": "Trail Shirt",
        "product": "Trail Shirt",
        "body": (
            "The Trail Shirt costs $68 and is final sale. "
            "It is garment dyed, so the color can rub onto a light bag for the first few wears. "
            "Wash it cold and inside out."
        ),
    },
    {
        "kind": "doc",
        "title": "Wool Beanie",
        "product": "Wool Beanie",
        "body": (
            "The Wool Beanie costs $42. "
            "It is a merino knit. Hand wash it and dry it flat. "
            "The Wool Beanie is not final sale."
        ),
    },
    {
        "kind": "ticket",
        "title": "Ticket T-441, shipping email in Promotions",
        "product": None,
        "body": (
            "Maya Chen could not find the shipping email for order HD-10482. "
            "The tracking note had landed in Gmail Promotions. We resent the email. "
            "If the shipping email is missing, check the Promotions folder and spam before opening a trace."
        ),
    },
    {
        "kind": "ticket",
        "title": "Ticket T-438, mark on a cuff",
        "product": "Wool Beanie",
        "body": (
            "Jonah Ellis received a Wool Beanie with a mark on the cuff. "
            "We approved an exchange and sent a replacement before the return arrived. "
            "Photograph a mark before washing so the desk can approve the exchange."
        ),
    },
]


def _ago(now: datetime, **kwargs: int) -> datetime:
    return now - timedelta(**kwargs)


def load_sample(db: Session, settings: Settings) -> dict[str, int]:
    existing = db.scalar(select(func.count()).select_from(Article))
    if existing:
        raise ConflictError("Halden is already loaded.")

    now = datetime.now(UTC)
    people = {
        "maya@example.com": Customer(name="Maya Chen", email="maya@example.com"),
        "jonah@example.com": Customer(name="Jonah Ellis", email="jonah@example.com"),
        "priya@example.com": Customer(name="Priya Shah", email="priya@example.com"),
        "elena@example.com": Customer(name="Elena Voss", email="elena@example.com"),
        "sam@example.com": Customer(name="Sam Ortiz", email="sam@example.com"),
    }
    db.add_all(people.values())
    db.flush()

    def add_order(
        email: str,
        number: str,
        status: str,
        total: int,
        city: str,
        region: str,
        placed_days: int,
        delivered_days: int | None,
        tracking: str | None,
        sku: str,
        item: str,
        final_sale: bool,
    ) -> None:
        order = Order(
            customer=people[email],
            number=number,
            status=status,
            total_cents=total,
            city=city,
            region=region,
            placed_at=_ago(now, days=placed_days),
            delivered_at=_ago(now, days=delivered_days) if delivered_days is not None else None,
            tracking=tracking,
        )
        order.items.append(
            OrderItem(sku=sku, name=item, qty=1, unit_cents=total, final_sale=final_sale)
        )
        db.add(order)

    add_order(
        "maya@example.com", "HD-10482", "delivered", 24800, "Portland", "OR",
        16, 12, "1Z9044182033", "RP-M", "Ridge Parka", False,
    )
    add_order(
        "jonah@example.com", "HD-10490", "shipped", 4200, "Austin", "TX",
        3, None, "1Z4412908831", "WB-O", "Wool Beanie", False,
    )
    add_order(
        "priya@example.com", "HD-10311", "delivered", 6800, "Chicago", "IL",
        9, 6, "1Z2201844310", "TS-M", "Trail Shirt", True,
    )
    add_order(
        "elena@example.com", "HD-10220", "cancelled", 24800, "Denver", "CO",
        20, None, None, "RP-S", "Ridge Parka", False,
    )
    add_order(
        "sam@example.com", "HD-10102", "refunded", 4200, "Seattle", "WA",
        50, 45, "1Z1002884412", "WB-C", "Wool Beanie", False,
    )

    stored: list[Article] = []
    for spec in ARTICLES:
        article = Article(
            kind=str(spec["kind"]),
            title=str(spec["title"]),
            body=str(spec["body"]),
            product=spec["product"],
            published=True,
            updated_at=now,
        )
        db.add(article)
        stored.append(article)
    db.commit()
    for article in stored:
        reindex_article(db, article, settings)

    customer_turn(
        db,
        token=None,
        name="Maya Chen",
        email="maya@example.com",
        message="Can I return the Ridge Parka on HD-10482?",
        settings=settings,
    )
    customer_turn(
        db,
        token=None,
        name="Jonah Ellis",
        email="jonah@example.com",
        message="This is unacceptable. I want a real person. Where is HD-10490?",
        settings=settings,
    )

    thread_count = db.scalar(select(func.count()).select_from(Conversation))
    passage_count = db.scalar(select(func.count()).select_from(Passage))
    return {
        "articles": len(stored),
        "orders": 5,
        "conversations": int(thread_count or 0),
        "passages": int(passage_count or 0),
    }
