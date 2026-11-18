import os

# Строка подключения берётся из окружения; по умолчанию — БД из Docker на localhost.
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+psycopg://app:app@localhost:5434/app_db",
)
