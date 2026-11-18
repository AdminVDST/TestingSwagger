# PostgreSQL для тестового REST API (FastAPI + Alembic).
# Сборка:  docker build -t testing-swagger-db .
# Запуск:  docker run -d --name testing-swagger-db -p 5432:5432 testing-swagger-db
FROM postgres:16-alpine

# Тестовые учётные данные (не для продакшена). Можно переопределить через -e при запуске.
ENV POSTGRES_USER=app \
    POSTGRES_PASSWORD=app \
    POSTGRES_DB=app_db \
    TZ=UTC

EXPOSE 5432

HEALTHCHECK --interval=5s --timeout=3s --retries=10 \
    CMD pg_isready -U "$POSTGRES_USER" -d "$POSTGRES_DB" || exit 1
