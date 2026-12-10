# TestingSwagger

Учебный REST API магазина: **FastAPI + PostgreSQL (Docker) + Alembic**.
БД поднимается в Docker и заполняется фиксированным набором тестовых (мок) данных
через миграцию Alembic. Все запросы проверяются через Swagger UI и pytest.

## Быстрый старт

```bash
docker compose up --build -d
```

- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc
- PostgreSQL: `localhost:5434` (внутри Docker-сети — `db:5432`), БД `app_db`, пользователь/пароль `app`/`app` (тестовые)

Первая сборка образа API скачивает зависимости из PyPI и может занять несколько минут
при медленной сети; повторные сборки используют кэш.

Контейнер `api` при старте сам выполняет `alembic upgrade head`
(миграция `0001` — схема, `0002` — мок-данные) и запускает uvicorn.

Если порты заняты: `DB_PORT=5435 API_PORT=8001 docker compose up --build -d`.

Сбросить БД к исходным данным:

```bash
docker compose down
docker compose up -d
```

## Запуск на учебной ВМ

```bash
docker compose -f docker-compose.yml -f docker-compose.prod.yml up --build -d
```

Production-override отключает публикацию порта PostgreSQL, включает автозапуск
контейнеров, постоянный том БД и ротацию логов. API доступен на порту 8000;
в группе безопасности ВМ необходимо разрешить входящий TCP на этот порт.

## Автотесты

Тесты ходят в настоящую PostgreSQL; каждый тест откатывает свою транзакцию,
поэтому мок-данные не меняются.

```bash
docker compose run --rm api pytest
```

По умолчанию pytest измеряет покрытие строк и ветвлений пакета `app` через pytest-cov.
Прогон завершается ошибкой, если суммарное покрытие ниже 100%.

## 10 видов запросов к БД

| № | Метод и путь | SQL |
|---|---|---|
| 1 | `GET /products?limit&offset` | `SELECT … LIMIT/OFFSET` + `COUNT(*)` |
| 2 | `GET /products/{id}` | `SELECT … WHERE id = ?` |
| 3 | `POST /products` | `INSERT` |
| 4 | `PUT /products/{id}` | `UPDATE` всех полей |
| 5 | `PATCH /products/{id}` | `UPDATE` переданных полей |
| 6 | `DELETE /products/{id}` | `DELETE` (409, если товар есть в заказах) |
| 7 | `GET /products/search?q&category_id&min_price&max_price&in_stock` | `WHERE`, `ILIKE`, диапазон цен |
| 8 | `GET /products/sorted?sort_by&order&limit` | `ORDER BY` |
| 9 | `GET /orders/{id}` | `JOIN` orders + users + order_items + products |
| 10 | `GET /stats/categories?min_products` | `LEFT JOIN`, `GROUP BY`, `COUNT/AVG/MIN/MAX/SUM`, `HAVING` |

Служебный: `GET /health` — проверка API и соединения с БД.

## Мок-данные (миграция `0002`)

- 5 категорий (категория «Игрушки» пустая — видна в статистике благодаря LEFT JOIN)
- 6 пользователей, 15 товаров (2 не в наличии), 6 заказов, 10 позиций заказов

## Структура

```
Dockerfile           # PostgreSQL 16
Dockerfile.api       # образ API
docker-compose.yml
docker-compose.prod.yml  # автозапуск, постоянный том БД, закрытый порт PostgreSQL
alembic/             # миграции: 0001 схема, 0002 мок-данные
app/
  main.py            # FastAPI-приложение
  models.py          # модели SQLAlchemy
  schemas.py         # схемы Pydantic
  routers/           # products, orders, stats
tests/               # pytest
```
