from decimal import Decimal
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Category, Product
from app.schemas import ProductCreate, ProductPage, ProductPatch, ProductRead, ProductUpdate

router = APIRouter(prefix="/products", tags=["products"])

SORT_COLUMNS = {
    "id": Product.id,
    "name": Product.name,
    "price": Product.price,
    "stock": Product.stock,
    "created_at": Product.created_at,
}

NOT_FOUND = {404: {"description": "Товар не найден"}}


def _get_product_or_404(db: Session, product_id: int) -> Product:
    product = db.get(Product, product_id)
    if product is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"Товар {product_id} не найден")
    return product


def _ensure_category_exists(db: Session, category_id: int) -> None:
    if db.get(Category, category_id) is None:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST, f"Категория {category_id} не существует"
        )


# Статические пути (/search, /sorted) объявлены раньше /{product_id}.


@router.get(
    "",
    response_model=ProductPage,
    summary="1. Список товаров с пагинацией",
    description="`SELECT ... ORDER BY id LIMIT :limit OFFSET :offset` + `SELECT COUNT(*)`.",
)
def list_products(
    limit: int = Query(10, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
):
    total = db.scalar(select(func.count()).select_from(Product))
    items = db.scalars(
        select(Product).order_by(Product.id).limit(limit).offset(offset)
    ).all()
    return ProductPage(total=total, limit=limit, offset=offset, items=items)


@router.get(
    "/search",
    response_model=list[ProductRead],
    summary="7. Поиск и фильтрация товаров",
    description=(
        "`WHERE name ILIKE '%q%' AND category_id = ? AND price BETWEEN ? AND ? "
        "AND stock > 0`. Все параметры необязательные и комбинируются через AND."
    ),
)
def search_products(
    q: str | None = Query(None, min_length=1, description="Подстрока в названии (без учёта регистра)"),
    category_id: int | None = Query(None),
    min_price: Decimal | None = Query(None, ge=0),
    max_price: Decimal | None = Query(None, ge=0),
    in_stock: bool | None = Query(None, description="true — только в наличии, false — только отсутствующие"),
    db: Session = Depends(get_db),
):
    if min_price is not None and max_price is not None and min_price > max_price:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "min_price больше max_price")

    stmt = select(Product)
    if q:
        stmt = stmt.where(Product.name.ilike(f"%{q}%"))
    if category_id is not None:
        stmt = stmt.where(Product.category_id == category_id)
    if min_price is not None:
        stmt = stmt.where(Product.price >= min_price)
    if max_price is not None:
        stmt = stmt.where(Product.price <= max_price)
    if in_stock is True:
        stmt = stmt.where(Product.stock > 0)
    elif in_stock is False:
        stmt = stmt.where(Product.stock == 0)
    return db.scalars(stmt.order_by(Product.id)).all()


@router.get(
    "/sorted",
    response_model=list[ProductRead],
    summary="8. Сортировка товаров",
    description="`SELECT ... ORDER BY <sort_by> <order>, id LIMIT :limit`.",
)
def sorted_products(
    sort_by: Literal["id", "name", "price", "stock", "created_at"] = "price",
    order: Literal["asc", "desc"] = "asc",
    limit: int = Query(10, ge=1, le=100),
    db: Session = Depends(get_db),
):
    column = SORT_COLUMNS[sort_by]
    column = column.desc() if order == "desc" else column.asc()
    return db.scalars(select(Product).order_by(column, Product.id).limit(limit)).all()


@router.get(
    "/{product_id}",
    response_model=ProductRead,
    summary="2. Товар по id",
    description="`SELECT ... WHERE id = :id`.",
    responses=NOT_FOUND,
)
def get_product(product_id: int, db: Session = Depends(get_db)):
    return _get_product_or_404(db, product_id)


@router.post(
    "",
    response_model=ProductRead,
    status_code=status.HTTP_201_CREATED,
    summary="3. Создать товар",
    description="`INSERT INTO products ... RETURNING *`.",
    responses={400: {"description": "Категория не существует"}},
)
def create_product(payload: ProductCreate, db: Session = Depends(get_db)):
    _ensure_category_exists(db, payload.category_id)
    product = Product(**payload.model_dump())
    db.add(product)
    db.commit()
    db.refresh(product)
    return product


@router.put(
    "/{product_id}",
    response_model=ProductRead,
    summary="4. Полностью обновить товар",
    description="`UPDATE products SET <все поля> WHERE id = :id`.",
    responses={**NOT_FOUND, 400: {"description": "Категория не существует"}},
)
def replace_product(product_id: int, payload: ProductUpdate, db: Session = Depends(get_db)):
    product = _get_product_or_404(db, product_id)
    _ensure_category_exists(db, payload.category_id)
    for field, value in payload.model_dump().items():
        setattr(product, field, value)
    db.commit()
    db.refresh(product)
    return product


@router.patch(
    "/{product_id}",
    response_model=ProductRead,
    summary="5. Частично обновить товар",
    description="`UPDATE products SET <только переданные поля> WHERE id = :id`.",
    responses={**NOT_FOUND, 400: {"description": "Категория не существует"}},
)
def patch_product(product_id: int, payload: ProductPatch, db: Session = Depends(get_db)):
    product = _get_product_or_404(db, product_id)
    data = payload.model_dump(exclude_unset=True)
    if "category_id" in data:
        _ensure_category_exists(db, data["category_id"])
    for field, value in data.items():
        setattr(product, field, value)
    db.commit()
    db.refresh(product)
    return product


@router.delete(
    "/{product_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="6. Удалить товар",
    description="`DELETE FROM products WHERE id = :id`. Товар, который есть в заказах, удалить нельзя (409).",
    responses={**NOT_FOUND, 409: {"description": "Товар используется в заказах"}},
)
def delete_product(product_id: int, db: Session = Depends(get_db)):
    product = _get_product_or_404(db, product_id)
    db.delete(product)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status.HTTP_409_CONFLICT, f"Товар {product_id} используется в заказах"
        )
    return Response(status_code=status.HTTP_204_NO_CONTENT)
