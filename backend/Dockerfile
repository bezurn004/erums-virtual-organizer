# Image for the ingest service and the API (docker-compose.yml picks the
# command: the default below runs ingest; the api service runs vtrade-api).
# Build context is the repository root (see docker-compose.yml).
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app/backend
COPY backend/pyproject.toml ./
COPY backend/src ./src
RUN pip install ".[dev]"

COPY backend/alembic.ini ./
COPY backend/tests ./tests
COPY ruff.toml /app/
COPY db-batch/seed /app/db-batch/seed
COPY samples /app/samples
COPY tools /app/tools

ENV VTRADE_SEED_DIR=/app/db-batch/seed
EXPOSE 47700 8000
CMD ["sh", "-c", "alembic upgrade head && vtrade-seed && vtrade-ingest"]
