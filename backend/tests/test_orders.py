from datetime import UTC, datetime, timedelta

from app.rag.orders import ItemView, OrderView, judge


def _order(status: str, *, days: int | None, final_sale: bool = False, name: str = "Ridge Parka") -> OrderView:
    now = datetime(2026, 12, 18, tzinfo=UTC)
    delivered = None if days is None else now - timedelta(days=days)
    return OrderView(
        number="HD-10482",
        status=status,
        delivered_at=delivered,
        city="Portland",
        region="OR",
        tracking="1Z9044182033" if status == "shipped" else None,
        items=(ItemView(name=name, final_sale=final_sale),),
    )


NOW = datetime(2026, 12, 18, tzinfo=UTC)


def test_delivered_inside_the_window_can_be_refunded():
    code, note = judge(_order("delivered", days=12), NOW)
    assert code == "refund"
    assert "30 days" in note
    assert "tags" in note


def test_final_sale_cannot_be_refunded():
    code, note = judge(_order("delivered", days=6, final_sale=True, name="Trail Shirt"), NOW)
    assert code == "final_sale"
    assert "final sale" in note


def test_unshipped_order_can_be_cancelled():
    code, note = judge(_order("placed", days=None), NOW)
    assert code == "cancel"
    assert "cancelled" in note


def test_shipped_order_has_to_wait():
    code, note = judge(_order("shipped", days=None), NOW)
    assert code == "wait"
    assert "1Z9044182033" in note


def test_old_delivery_is_closed():
    code, note = judge(_order("delivered", days=40), NOW)
    assert code == "closed"
    assert "30 days" in note
