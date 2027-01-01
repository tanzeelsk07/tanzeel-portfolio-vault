FROM python:3.12-slim AS builder

ENV PIP_NO_CACHE_DIR=1 PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /build

COPY pyproject.toml README.md ./
COPY src ./src
RUN pip install --prefix=/install .

FROM python:3.12-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PORT=8005 HOST=0.0.0.0 LOG_FORMAT=json DB_PATH=/app/artifacts/annotation_store.db
RUN groupadd --system aieval && useradd --system --gid aieval --home /app aieval
WORKDIR /app

COPY --from=builder /install /usr/local
COPY --chown=aieval:aieval src ./src
COPY --chown=aieval:aieval rubrics ./rubrics
COPY --chown=aieval:aieval migrations ./migrations
COPY --chown=aieval:aieval web ./web
COPY --chown=aieval:aieval index.html ./index.html
RUN mkdir -p /app/artifacts && chown aieval:aieval /app/artifacts

USER aieval
EXPOSE 8005

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8005/health', timeout=3)"

CMD ["uvicorn", "ai_eval_suite.api.server:app", "--host", "0.0.0.0", "--port", "8005"]
