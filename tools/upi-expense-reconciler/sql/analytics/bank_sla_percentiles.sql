-- Bank settlement latency SLA percentiles (DuckDB dialect).
SELECT
    b.institution,
    COUNT(*) AS settled_matches,
    ROUND(AVG(GREATEST(0.0, epoch(CAST(b.tx_date AS TIMESTAMP)) - epoch(CAST(u.tx_date AS TIMESTAMP))) / 3600.0), 2) AS avg_lag_hours,
    ROUND(quantile_cont(GREATEST(0.0, epoch(CAST(b.tx_date AS TIMESTAMP)) - epoch(CAST(u.tx_date AS TIMESTAMP))) / 3600.0, 0.50), 2) AS p50_lag_hours,
    ROUND(quantile_cont(GREATEST(0.0, epoch(CAST(b.tx_date AS TIMESTAMP)) - epoch(CAST(u.tx_date AS TIMESTAMP))) / 3600.0, 0.95), 2) AS p95_lag_hours,
    ROUND(quantile_cont(GREATEST(0.0, epoch(CAST(b.tx_date AS TIMESTAMP)) - epoch(CAST(u.tx_date AS TIMESTAMP))) / 3600.0, 0.99), 2) AS p99_lag_hours
FROM upi_tx u
JOIN bank_tx b ON u.ref_id = b.ref_id
WHERE b.status IN ('COMPLETED', 'SETTLED', 'SUCCESS')
GROUP BY b.institution
ORDER BY p95_lag_hours DESC;
