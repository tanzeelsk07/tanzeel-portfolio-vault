FROM python:3.12-slim AS builder

ENV PIP_NO_CACHE_DIR=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /build
COPY pyproject.toml README.md ./
COPY src ./src
RUN pip install --upgrade pip && pip wheel --no-deps --wheel-dir /wheels .

FROM python:3.12-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    HOST=0.0.0.0 \
    PORT=8007 \
    LOG_FORMAT=json \
    LOG_LEVEL=INFO

RUN addgroup --system app && adduser --system --ingroup app app
WORKDIR /app

COPY --from=builder /wheels /wheels
COPY pyproject.toml README.md ./
COPY src ./src
COPY web ./web
COPY index.html ./
COPY data ./data
COPY uefn_verse ./uefn_verse
COPY ue5_plugin ./ue5_plugin

RUN pip install --no-cache-dir fastapi pydantic uvicorn httpx pyyaml python-multipart duckdb pyarrow \
    && pip install --no-cache-dir --no-deps /wheels/*.whl \
    && rm -rf /wheels \
    && chown -R app:app /app

USER app
EXPOSE 8007

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
  CMD python3 -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8007/health', timeout=3).read()"

CMD ["uvicorn", "ue5_qa.api.server:app", "--host", "0.0.0.0", "--port", "8007"]
