from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Order, OrderItem, Product, User
from app.schemas import OrderDetail, OrderItemDetail

router = APIRouter(prefix="/orders", tags=["orders"])


@router.get(
    "/{order_id}",
    response_model=OrderDetail,
    summary="9. Детали заказа (JOIN)",
    description=(
        "Один запрос с JOIN по четырём таблицам: `orders JOIN users "
        "LEFT JOIN order_items LEFT JOIN products`. Итог считается по позициям."
    ),
    responses={404: {"description": "Заказ не найден"}},
)
def get_order_details(order_id: int, db: Session = Depends(get_db)):
    stmt = (
        select(
            Order.id,
            Order.status,
            Order.created_at,
            User.id.label("user_id"),
            User.email,
            User.full_name,
            OrderItem.product_id,
            Product.name.label("product_name"),
            OrderItem.quantity,
            OrderItem.unit_price,
        )
        .join(User, User.id == Order.user_id)
        .outerjoin(OrderItem, OrderItem.order_id == Order.id)
        .outerjoin(Product, Product.id == OrderItem.product_id)
        .where(Order.id == order_id)
        .order_by(OrderItem.id)
    )
    rows = db.execute(stmt).all()
    if not rows:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"Заказ {order_id} не найден")

    items = [
        OrderItemDetail(
            product_id=r.product_id,
            product_name=r.product_name,
            quantity=r.quantity,
            unit_price=r.unit_price,
            line_total=r.unit_price * r.quantity,
        )
        for r in rows
        if r.product_id is not None  # заказ без позиций даёт одну строку с NULL
    ]
    first = rows[0]
    return OrderDetail(
        id=first.id,
        status=first.status,
        created_at=first.created_at,
        user_id=first.user_id,
        user_email=first.email,
        user_full_name=first.full_name,
        items=items,
        items_count=len(items),
        total=sum((i.line_total for i in items), Decimal("0.00")),
    )
