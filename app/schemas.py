from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, model_validator

Money = Decimal

PRODUCT_EXAMPLE = {
    "name": "Игровая мышь Swift",
    "description": "Проводная мышь, 16000 DPI",
    "price": "2490.00",
    "stock": 30,
    "category_id": 1,
}


class ProductBase(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    description: str | None = None
    price: Money = Field(gt=0, max_digits=10, decimal_places=2)
    stock: int = Field(ge=0)
    category_id: int


class ProductCreate(ProductBase):
    model_config = ConfigDict(json_schema_extra={"examples": [PRODUCT_EXAMPLE]})


class ProductUpdate(ProductBase):
    """PUT: передаются все поля, объект заменяется целиком."""

    model_config = ConfigDict(json_schema_extra={"examples": [PRODUCT_EXAMPLE]})


class ProductPatch(BaseModel):
    """PATCH: передаются только изменяемые поля."""

    model_config = ConfigDict(
        json_schema_extra={"examples": [{"price": "1990.00", "stock": 5}]}
    )

    name: str | None = Field(None, min_length=1, max_length=200)
    description: str | None = None
    price: Money | None = Field(None, gt=0, max_digits=10, decimal_places=2)
    stock: int | None = Field(None, ge=0)
    category_id: int | None = None

    @model_validator(mode="after")
    def forbid_null_for_required(self) -> "ProductPatch":
        # description может быть null, остальные поля в БД NOT NULL.
        for field in ("name", "price", "stock", "category_id"):
            if field in self.model_fields_set and getattr(self, field) is None:
                raise ValueError(f"Поле '{field}' не может быть null")
        return self


class ProductRead(ProductBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime


class ProductPage(BaseModel):
    total: int
    limit: int
    offset: int
    items: list[ProductRead]


class OrderItemDetail(BaseModel):
    product_id: int
    product_name: str
    quantity: int
    unit_price: Money
    line_total: Money


class OrderDetail(BaseModel):
    id: int
    status: str
    created_at: datetime
    user_id: int
    user_email: str
    user_full_name: str
    items: list[OrderItemDetail]
    items_count: int
    total: Money


class CategoryStats(BaseModel):
    category_id: int
    category_name: str
    products_count: int
    avg_price: Money | None
    min_price: Money | None
    max_price: Money | None
    total_stock: int
