# syntax=docker/dockerfile:1.7
FROM python:3.12-slim AS builder

WORKDIR /build
ENV PIP_NO_CACHE_DIR=1 PYTHONDONTWRITEBYTECODE=1

COPY pyproject.toml ./
COPY src ./src
RUN python -m pip install --upgrade pip \
    && python -m pip install --target /install-deps fastapi pydantic uvicorn httpx pyyaml python-multipart

FROM python:3.12-slim AS runtime

RUN groupadd --system auditor && useradd --system --gid auditor --home-dir /app auditor
WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app/deps:/app/src \
    HOST=0.0.0.0 \
    PORT=8003 \
    SQLITE_PATH=/tmp/audit_store.db \
    POLICIES_DIR=/app/policies \
    MIGRATIONS_DIR=/app/migrations \
    LOG_FORMAT=json

COPY --from=builder /install-deps /app/deps
COPY src /app/src
COPY policies /app/policies
COPY migrations /app/migrations
COPY index.html /app/index.html
COPY web /app/web
COPY data /app/data
COPY schemas /app/schemas
COPY openapi /app/openapi

RUN chown -R auditor:auditor /app
USER auditor

EXPOSE 8003

HEALTHCHECK --interval=15s --timeout=3s --start-period=10s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8003/health', timeout=2)"

CMD ["python", "-m", "uvicorn", "rag_auditor.api.server:app", "--host", "0.0.0.0", "--port", "8003", "--workers", "2"]
