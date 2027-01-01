-- 003_analytical_views.sql: Standard SQL views powering KPI dashboards and legacy queries.
DROP VIEW IF EXISTS v_open_anomalies;
CREATE VIEW v_open_anomalies AS
SELECT
    code,
    severity,
    COUNT(*) AS total,
    ROUND(AVG(risk_score), 1) AS avg_risk_score,
    ROUND(SUM(amount_delta), 2) AS total_inr_delta
FROM findings
GROUP BY code, severity
ORDER BY total DESC, avg_risk_score DESC;

DROP VIEW IF EXISTS v_monthly_net;
CREATE VIEW v_monthly_net AS
SELECT
    month,
    ROUND(SUM(CASE WHEN tx_type IN ('REFUND', 'CHARGEBACK', 'REVERSAL') THEN -amount ELSE amount END), 2) AS net_inr,
    ROUND(SUM(CASE WHEN tx_type IN ('REFUND', 'CHARGEBACK', 'REVERSAL') THEN amount ELSE 0 END), 2) AS refund_inr,
    COUNT(*) AS tx_count
FROM upi_tx
WHERE status IN ('COMPLETED', 'SETTLED', 'SUCCESS')
GROUP BY month
ORDER BY month;

DROP VIEW IF EXISTS v_merchant_cohorts;
CREATE VIEW v_merchant_cohorts AS
SELECT
    merchant,
    category,
    COUNT(*) AS tx_count,
    ROUND(SUM(amount), 2) AS total_inr,
    ROUND(AVG(amount), 2) AS avg_ticket_inr,
    MIN(tx_date) AS first_seen,
    MAX(tx_date) AS last_seen
FROM upi_tx
WHERE status IN ('COMPLETED', 'SETTLED', 'SUCCESS') AND tx_type = 'DEBIT'
GROUP BY merchant, category
ORDER BY total_inr DESC;
