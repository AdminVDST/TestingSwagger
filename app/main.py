from fastapi import Depends, FastAPI
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.database import get_db
from app.routers import orders, products, stats

app = FastAPI(
    title="TestingSwagger — Shop API",
    version="1.0.0",
    description=(
        "Учебный REST API магазина на FastAPI + PostgreSQL (Docker) + Alembic.\n\n"
        "10 основных видов запросов к БД пронумерованы в названиях эндпоинтов: "
        "CRUD товаров (1–6), фильтрация (7), сортировка (8), JOIN (9), агрегация (10)."
    ),
    openapi_tags=[
        {"name": "products", "description": "Товары: CRUD, поиск, сортировка"},
        {"name": "orders", "description": "Заказы: выборка с JOIN"},
        {"name": "stats", "description": "Аналитика: GROUP BY и агрегатные функции"},
        {"name": "service", "description": "Служебные эндпоинты"},
    ],
)

app.include_router(products.router)
app.include_router(orders.router)
app.include_router(stats.router)


@app.get("/health", tags=["service"], summary="Проверка доступности API и БД")
def health(db: Session = Depends(get_db)):
    db.execute(text("SELECT 1"))
    return {"status": "ok", "database": "ok"}
