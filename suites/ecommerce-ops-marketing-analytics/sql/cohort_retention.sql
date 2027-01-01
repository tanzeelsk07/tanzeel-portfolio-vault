-- DuckDB Cohort Retention Matrix (active customers by cohort month and period offset)
WITH base AS (
  SELECT
    cohort_month,
    order_month,
    customer_id,
    CAST((CAST(substr(order_month, 1, 4) AS INT) - CAST(substr(cohort_month, 1, 4) AS INT)) * 12
       + (CAST(substr(order_month, 6, 2) AS INT) - CAST(substr(cohort_month, 6, 2) AS INT)) AS INT) AS period_idx
  FROM orders
),
cohort_sizes AS (
  SELECT cohort_month, COUNT(DISTINCT customer_id) AS cohort_size
  FROM base
  WHERE period_idx = 0
  GROUP BY cohort_month
)
SELECT
  b.cohort_month,
  b.period_idx,
  COUNT(DISTINCT b.customer_id) AS active_customers,
  c.cohort_size,
  ROUND(100.0 * COUNT(DISTINCT b.customer_id) / NULLIF(c.cohort_size, 0), 2) AS retention_pct
FROM base b
JOIN cohort_sizes c USING (cohort_month)
WHERE b.period_idx >= 0
GROUP BY b.cohort_month, b.period_idx, c.cohort_size
ORDER BY b.cohort_month, b.period_idx;
