"""seed mock data

Фиксированный набор тестовых данных: одинаковый при каждом запуске,
поэтому результаты запросов в Swagger и pytest предсказуемы.

Revision ID: 0002
Revises: 0001
Create Date: 2026-11-18
"""
from collections.abc import Sequence
from decimal import Decimal as D

import sqlalchemy as sa
from alembic import op

revision: str = "0002"
down_revision: str | None = "0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

categories = sa.table("categories", sa.column("id", sa.Integer), sa.column("name", sa.String))
users = sa.table(
    "users",
    sa.column("id", sa.Integer),
    sa.column("email", sa.String),
    sa.column("full_name", sa.String),
)
products = sa.table(
    "products",
    sa.column("id", sa.Integer),
    sa.column("name", sa.String),
    sa.column("description", sa.Text),
    sa.column("price", sa.Numeric),
    sa.column("stock", sa.Integer),
    sa.column("category_id", sa.Integer),
)
orders = sa.table(
    "orders",
    sa.column("id", sa.Integer),
    sa.column("user_id", sa.Integer),
    sa.column("status", sa.String),
)
order_items = sa.table(
    "order_items",
    sa.column("id", sa.Integer),
    sa.column("order_id", sa.Integer),
    sa.column("product_id", sa.Integer),
    sa.column("quantity", sa.Integer),
    sa.column("unit_price", sa.Numeric),
)

CATEGORIES = [
    (1, "Электроника"),
    (2, "Книги"),
    (3, "Одежда"),
    (4, "Дом и сад"),
    (5, "Игрушки"),  # пустая категория — видна в LEFT JOIN статистики
]

USERS = [
    (1, "ivan.petrov@example.com", "Иван Петров"),
    (2, "maria.ivanova@example.com", "Мария Иванова"),
    (3, "alexey.smirnov@example.com", "Алексей Смирнов"),
    (4, "olga.kuznetsova@example.com", "Ольга Кузнецова"),
    (5, "dmitry.sokolov@example.com", "Дмитрий Соколов"),
    (6, "anna.popova@example.com", "Анна Попова"),  # без заказов
]

# (id, name, description, price, stock, category_id)
PRODUCTS = [
    (1, "Смартфон Nova X", "6.5\" OLED, 128 ГБ", D("29990.00"), 25, 1),
    (2, "Ноутбук Air 14", "14\", 16 ГБ RAM, SSD 512 ГБ", D("74990.00"), 10, 1),
    (3, "Беспроводные наушники", "Bluetooth 5.3, шумоподавление", D("5990.00"), 50, 1),
    (4, "Умные часы Pulse", None, D("12990.00"), 0, 1),
    (5, "Мастер и Маргарита", "М. А. Булгаков, твёрдый переплёт", D("690.00"), 40, 2),
    (6, "Python. К вершинам мастерства", "Л. Рамальо, 2-е издание", D("3290.00"), 15, 2),
    (7, "Чистый код", "Р. Мартин", D("1890.00"), 22, 2),
    (8, "Футболка хлопковая", "100% хлопок, размеры S–XL", D("990.00"), 100, 3),
    (9, "Джинсы классические", None, D("3490.00"), 35, 3),
    (10, "Куртка демисезонная", "Водоотталкивающая ткань", D("8990.00"), 12, 3),
    (11, "Кофемашина Barista", "Рожковая, 15 бар", D("24990.00"), 7, 4),
    (12, "Набор посуды", "6 предметов, нержавеющая сталь", D("4590.00"), 18, 4),
    (13, "Настольная лампа LED", None, D("1990.00"), 0, 4),
    (14, "Робот-пылесос", "Влажная и сухая уборка", D("19990.00"), 9, 4),
    (15, "Плед флисовый", "150×200 см", D("1290.00"), 60, 4),
]

ORDERS = [
    (1, 1, "delivered"),
    (2, 1, "new"),
    (3, 2, "paid"),
    (4, 3, "shipped"),
    (5, 4, "cancelled"),
    (6, 5, "new"),
]

# (id, order_id, product_id, quantity, unit_price)
ORDER_ITEMS = [
    (1, 1, 1, 1, D("29990.00")),
    (2, 1, 3, 2, D("5990.00")),
    (3, 2, 5, 1, D("690.00")),
    (4, 2, 7, 1, D("1890.00")),
    (5, 3, 2, 1, D("74990.00")),
    (6, 4, 8, 3, D("990.00")),
    (7, 4, 9, 1, D("3490.00")),
    (8, 5, 11, 1, D("24990.00")),
    (9, 6, 12, 1, D("4590.00")),
    (10, 6, 15, 2, D("1290.00")),
]

TABLES_IN_INSERT_ORDER = ["categories", "users", "products", "orders", "order_items"]


def upgrade() -> None:
    op.bulk_insert(categories, [dict(id=i, name=n) for i, n in CATEGORIES])
    op.bulk_insert(users, [dict(id=i, email=e, full_name=f) for i, e, f in USERS])
    op.bulk_insert(
        products,
        [
            dict(id=i, name=n, description=d, price=p, stock=s, category_id=c)
            for i, n, d, p, s, c in PRODUCTS
        ],
    )
    op.bulk_insert(orders, [dict(id=i, user_id=u, status=s) for i, u, s in ORDERS])
    op.bulk_insert(
        order_items,
        [
            dict(id=i, order_id=o, product_id=p, quantity=q, unit_price=up)
            for i, o, p, q, up in ORDER_ITEMS
        ],
    )

    # id вставлены явно — сдвигаем последовательности, чтобы новые записи не конфликтовали.
    for table in TABLES_IN_INSERT_ORDER:
        op.execute(
            f"SELECT setval(pg_get_serial_sequence('{table}', 'id'), "
            f"(SELECT MAX(id) FROM {table}))"
        )


def downgrade() -> None:
    for table in reversed(TABLES_IN_INSERT_ORDER):
        op.execute(f"DELETE FROM {table}")
