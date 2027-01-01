# Warehouse & DuckDB SQL Models

SQLite WAL (`migrations/001_initial_schema.sql`) handles idempotent writes for `orders`, `support_tickets`, `refund_cases`, and `marketing_touchpoints`. Analytical endpoints materialize Arrow tables in memory and run vectorized DuckDB queries from `sql/`:

- `cohort_retention.sql` — Monthly acquisition cohort survival matrix.
- `rfm_segmentation.sql` — NTILE(5) Recency/Frequency/Monetary scoring into 5 lifecycle segments.
- `unit_economics.sql` — Per-channel CM1/CM2/CM3 waterfall aggregation.
- `multi_touch_attribution.sql` — SQL linear attribution across conversion journeys.
