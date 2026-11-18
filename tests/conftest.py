"""Тесты работают с реальной PostgreSQL из Docker.

Каждый тест выполняется внутри транзакции, которая откатывается в конце,
поэтому мок-данные из миграции остаются нетронутыми.
"""
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.database import engine, get_db
from app.main import app

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture(scope="session", autouse=True)
def migrated_db():
    command.upgrade(Config(str(ROOT / "alembic.ini")), "head")


@pytest.fixture
def db_session():
    connection = engine.connect()
    transaction = connection.begin()
    # commit() внутри эндпоинтов фиксирует только SAVEPOINT, внешняя транзакция откатывается.
    session = Session(bind=connection, join_transaction_mode="create_savepoint")
    try:
        yield session
    finally:
        session.close()
        transaction.rollback()
        connection.close()


@pytest.fixture
def client(db_session):
    app.dependency_overrides[get_db] = lambda: db_session
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
