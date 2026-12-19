from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy import or_, select
from sqlalchemy.orm import Session, selectinload

from app.api.deps import current_user
from app.api.present import order_out
from app.core.database import get_db
from app.core.errors import NotFoundError
from app.models import Customer, Order, User
from app.schemas.io import OrderOut

router = APIRouter(prefix="/orders", tags=["orders"])


def _with_bits():
    return (selectinload(Order.items), selectinload(Order.customer))


@router.get("", response_model=list[OrderOut])
def list_orders(
    q: str = "",
    db: Session = Depends(get_db),
    _: Annotated[User, Depends(current_user)] = None,  # type: ignore[assignment]
) -> list[OrderOut]:
    stmt = select(Order).options(*_with_bits()).order_by(Order.placed_at.desc()).limit(50)
    needle = q.strip()
    if needle:
        like = f"%{needle}%"
        stmt = stmt.join(Customer).where(
            or_(Order.number.ilike(like), Customer.email.ilike(like), Customer.name.ilike(like))
        )
    return [order_out(order) for order in db.scalars(stmt).all()]


@router.get("/{number}", response_model=OrderOut)
def read_order(
    number: str,
    db: Session = Depends(get_db),
    _: Annotated[User, Depends(current_user)] = None,  # type: ignore[assignment]
) -> OrderOut:
    order = db.scalar(
        select(Order)
        .where(Order.number == number.strip().upper())
        .options(*_with_bits())
    )
    if order is None:
        raise NotFoundError("That order doesn't exist.")
    return order_out(order)
