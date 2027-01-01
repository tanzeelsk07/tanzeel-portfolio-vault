FROM python:3.12-slim AS builder

ENV PIP_NO_CACHE_DIR=1 PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /build

COPY pyproject.toml README.md ./
COPY src ./src
RUN pip install --prefix=/install .

FROM python:3.12-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PORT=8006 HOST=0.0.0.0 LOG_FORMAT=json DB_PATH=/app/artifacts/ecom_ops.db
RUN groupadd --system ecomops && useradd --system --gid ecomops --home /app ecomops
WORKDIR /app

COPY --from=builder /install /usr/local
COPY --chown=ecomops:ecomops src ./src
COPY --chown=ecomops:ecomops policies ./policies
COPY --chown=ecomops:ecomops migrations ./migrations
COPY --chown=ecomops:ecomops sql ./sql
COPY --chown=ecomops:ecomops web ./web
COPY --chown=ecomops:ecomops index.html ./index.html
RUN mkdir -p /app/artifacts && chown ecomops:ecomops /app/artifacts

USER ecomops
EXPOSE 8006

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8006/health', timeout=3)"

CMD ["uvicorn", "ecom_ops.api.server:app", "--host", "0.0.0.0", "--port", "8006"]
