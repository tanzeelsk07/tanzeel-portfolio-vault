FROM python:3.12-slim AS builder

ENV PIP_NO_CACHE_DIR=1 PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /build

COPY pyproject.toml README.md ./
COPY src ./src
RUN pip install --prefix=/install .

FROM python:3.12-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PORT=8004 HOST=0.0.0.0 LOG_FORMAT=json
RUN groupadd --system studio && useradd --system --gid studio --home /app studio
WORKDIR /app

COPY --from=builder /install /usr/local
COPY --chown=studio:studio src ./src
COPY --chown=studio:studio presets ./presets
COPY --chown=studio:studio web ./web
COPY --chown=studio:studio index.html ./index.html
COPY --chown=studio:studio wcag_audit.py ./wcag_audit.py

USER studio
EXPOSE 8004

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8004/health', timeout=3)"

CMD ["uvicorn", "token_studio.api.server:app", "--host", "0.0.0.0", "--port", "8004"]
