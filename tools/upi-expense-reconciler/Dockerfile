# Multi-stage production Dockerfile for upi-expense-reconciler
FROM python:3.12-slim AS builder
WORKDIR /build
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
COPY pyproject.toml README.md ./
COPY src ./src
COPY migrations ./migrations
COPY sql ./sql
RUN pip install --no-cache-dir --prefix=/install ".[api,analytics,cli,sdk]"

FROM python:3.12-slim AS runtime
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=8001 \
    LOG_FORMAT=json \
    LOG_LEVEL=INFO \
    ARTIFACTS_DIR=/app/artifacts

RUN groupadd --system --gid 1001 reconciler \
    && useradd --system --uid 1001 --gid reconciler --create-home reconciler \
    && mkdir -p /app/artifacts \
    && chown -R reconciler:reconciler /app

COPY --from=builder /install /usr/local
COPY migrations ./migrations
COPY sql ./sql
COPY data ./data
COPY web ./web
COPY index.html ./

USER reconciler
EXPOSE 8001

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
  CMD python3 -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8001/health', timeout=3).read()"

CMD ["uvicorn", "upi_reconciler.api.app:create_app", "--factory", "--host", "0.0.0.0", "--port", "8001", "--no-access-log"]
