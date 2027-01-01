# Threat Model

1. **SQL Injection:** SQLite inserts use parameterized placeholders; DuckDB model runner whitelists exact filenames (`cohort_retention`, `rfm_segmentation`, `unit_economics`, `multi_touch_attribution`).
2. **Oversized Payloads:** Middleware enforces an `8 MiB` `Content-Length` cap (`HTTP 413`).
3. **Least Privilege:** Non-root container user `ecomops`.
4. **Input Integrity:** Pydantic v2 `extra="forbid"` rejects unexpected properties and negative monetary inputs.
