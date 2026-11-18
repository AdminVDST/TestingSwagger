from decimal import Decimal

NEW_PRODUCT = {
    "name": "Игровая мышь Swift",
    "description": "Проводная мышь",
    "price": "2490.50",
    "stock": 30,
    "category_id": 1,
}


def test_health(client):
    assert client.get("/health").json() == {"status": "ok", "database": "ok"}


# 1. Список с пагинацией
def test_list_products_pagination(client):
    page = client.get("/products", params={"limit": 5, "offset": 0}).json()
    assert page["total"] == 15
    assert [p["id"] for p in page["items"]] == [1, 2, 3, 4, 5]

    last = client.get("/products", params={"limit": 10, "offset": 10}).json()
    assert [p["id"] for p in last["items"]] == [11, 12, 13, 14, 15]


def test_list_products_invalid_limit(client):
    assert client.get("/products", params={"limit": 0}).status_code == 422


# 2. Получение по id
def test_get_product(client):
    resp = client.get("/products/1")
    assert resp.status_code == 200
    body = resp.json()
    assert body["name"] == "Смартфон Nova X"
    assert Decimal(body["price"]) == Decimal("29990.00")


def test_get_product_not_found(client):
    assert client.get("/products/9999").status_code == 404


# 3. Создание
def test_create_product(client):
    resp = client.post("/products", json=NEW_PRODUCT)
    assert resp.status_code == 201
    created = resp.json()
    assert created["id"] > 15
    assert Decimal(created["price"]) == Decimal("2490.50")
    assert client.get(f"/products/{created['id']}").json()["name"] == NEW_PRODUCT["name"]


def test_create_product_unknown_category(client):
    resp = client.post("/products", json={**NEW_PRODUCT, "category_id": 999})
    assert resp.status_code == 400


def test_create_product_validation(client):
    assert client.post("/products", json={**NEW_PRODUCT, "price": "-1"}).status_code == 422
    assert client.post("/products", json={"name": "без цены"}).status_code == 422


# 4. Полное обновление (PUT)
def test_replace_product(client):
    payload = {**NEW_PRODUCT, "name": "Новое имя", "description": None, "category_id": 2}
    resp = client.put("/products/1", json=payload)
    assert resp.status_code == 200
    body = resp.json()
    assert body["name"] == "Новое имя"
    assert body["description"] is None
    assert body["category_id"] == 2


def test_replace_product_not_found(client):
    assert client.put("/products/9999", json=NEW_PRODUCT).status_code == 404


# 5. Частичное обновление (PATCH)
def test_patch_product(client):
    resp = client.patch("/products/3", json={"stock": 7})
    assert resp.status_code == 200
    body = resp.json()
    assert body["stock"] == 7
    assert body["name"] == "Беспроводные наушники"  # остальные поля не изменились


def test_patch_product_null_required_field(client):
    assert client.patch("/products/3", json={"name": None}).status_code == 422


# 6. Удаление
def test_delete_product(client):
    product_id = client.post("/products", json=NEW_PRODUCT).json()["id"]
    assert client.delete(f"/products/{product_id}").status_code == 204
    assert client.get(f"/products/{product_id}").status_code == 404


def test_delete_product_used_in_orders(client):
    assert client.delete("/products/1").status_code == 409
    assert client.get("/products/1").status_code == 200


def test_delete_product_not_found(client):
    assert client.delete("/products/9999").status_code == 404


# 7. Поиск и фильтрация
def test_search_by_name_case_insensitive(client):
    found = client.get("/products/search", params={"q": "НАУШНИКИ"}).json()
    assert [p["id"] for p in found] == [3]


def test_search_by_price_range(client):
    found = client.get("/products/search", params={"min_price": 1000, "max_price": 2000}).json()
    assert [p["id"] for p in found] == [7, 13, 15]


def test_search_combined_filters(client):
    found = client.get("/products/search", params={"category_id": 4, "in_stock": "true"}).json()
    assert [p["id"] for p in found] == [11, 12, 14, 15]

    out_of_stock = client.get("/products/search", params={"in_stock": "false"}).json()
    assert [p["id"] for p in out_of_stock] == [4, 13]


def test_search_invalid_price_range(client):
    resp = client.get("/products/search", params={"min_price": 500, "max_price": 100})
    assert resp.status_code == 400


# 8. Сортировка
def test_sorted_by_price_desc(client):
    found = client.get("/products/sorted", params={"sort_by": "price", "order": "desc", "limit": 3}).json()
    assert [p["id"] for p in found] == [2, 1, 11]


def test_sorted_by_price_asc(client):
    found = client.get("/products/sorted", params={"sort_by": "price", "limit": 2}).json()
    assert [p["id"] for p in found] == [5, 8]


def test_sorted_invalid_field(client):
    assert client.get("/products/sorted", params={"sort_by": "password"}).status_code == 422


# 9. JOIN
def test_order_details(client):
    resp = client.get("/orders/1")
    assert resp.status_code == 200
    body = resp.json()
    assert body["user_email"] == "ivan.petrov@example.com"
    assert body["status"] == "delivered"
    assert body["items_count"] == 2
    assert [i["product_name"] for i in body["items"]] == ["Смартфон Nova X", "Беспроводные наушники"]
    assert Decimal(body["items"][1]["line_total"]) == Decimal("11980.00")
    assert Decimal(body["total"]) == Decimal("41970.00")


def test_order_details_not_found(client):
    assert client.get("/orders/9999").status_code == 404


# 10. Агрегация
def test_category_stats(client):
    stats = {row["category_id"]: row for row in client.get("/stats/categories").json()}
    assert len(stats) == 5

    electronics = stats[1]
    assert electronics["products_count"] == 4
    assert Decimal(electronics["avg_price"]) == Decimal("30990.00")
    assert Decimal(electronics["min_price"]) == Decimal("5990.00")
    assert Decimal(electronics["max_price"]) == Decimal("74990.00")
    assert electronics["total_stock"] == 85

    toys = stats[5]  # пустая категория попадает в результат благодаря LEFT JOIN
    assert toys["products_count"] == 0
    assert toys["avg_price"] is None
    assert toys["total_stock"] == 0


def test_category_stats_having(client):
    stats = client.get("/stats/categories", params={"min_products": 4}).json()
    assert [row["category_id"] for row in stats] == [1, 4]
