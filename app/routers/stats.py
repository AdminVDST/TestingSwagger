from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Category, Product
from app.schemas import CategoryStats

router = APIRouter(prefix="/stats", tags=["stats"])


@router.get(
    "/categories",
    response_model=list[CategoryStats],
    summary="10. Статистика по категориям (агрегация)",
    description=(
        "`categories LEFT JOIN products GROUP BY category` с `COUNT`, `AVG`, "
        "`MIN`, `MAX`, `SUM` и `HAVING COUNT(products.id) >= :min_products`."
    ),
)
def category_stats(
    min_products: int = Query(0, ge=0, description="HAVING: минимум товаров в категории"),
    db: Session = Depends(get_db),
):
    products_count = func.count(Product.id)
    stmt = (
        select(
            Category.id.label("category_id"),
            Category.name.label("category_name"),
            products_count.label("products_count"),
            func.round(func.avg(Product.price), 2).label("avg_price"),
            func.min(Product.price).label("min_price"),
            func.max(Product.price).label("max_price"),
            func.coalesce(func.sum(Product.stock), 0).label("total_stock"),
        )
        .outerjoin(Product, Product.category_id == Category.id)
        .group_by(Category.id, Category.name)
        .having(products_count >= min_products)
        .order_by(Category.id)
    )
    return [CategoryStats(**row._mapping) for row in db.execute(stmt)]
