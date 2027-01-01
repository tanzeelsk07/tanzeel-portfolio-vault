# syntax=docker/dockerfile:1.7
FROM python:3.12-slim AS builder

WORKDIR /build
ENV PIP_NO_CACHE_DIR=1 PYTHONDONTWRITEBYTECODE=1

COPY pyproject.toml ./
COPY src ./src
RUN python -m pip install --upgrade pip build \
    && python -m pip wheel --wheel-dir /wheels --no-deps . \
    && python -m pip install --target /install-deps fastapi pydantic uvicorn httpx

FROM python:3.12-slim AS runtime

RUN groupadd --system healer && useradd --system --gid healer --home-dir /app healer
WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app/deps:/app/src \
    HOST=0.0.0.0 \
    PORT=8002 \
    LOG_FORMAT=json

COPY --from=builder /install-deps /app/deps
COPY src /app/src
COPY index.html /app/index.html
COPY web /app/web
COPY data /app/data
COPY schemas /app/schemas
COPY openapi /app/openapi

RUN chown -R healer:healer /app
USER healer

EXPOSE 8002

HEALTHCHECK --interval=15s --timeout=3s --start-period=10s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8002/health', timeout=2)"

CMD ["python", "-m", "uvicorn", "json_healer.api.server:app", "--host", "0.0.0.0", "--port", "8002", "--workers", "2"]
