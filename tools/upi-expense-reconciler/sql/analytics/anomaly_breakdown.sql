-- Anomaly breakdown grouped by reason code, severity, and pipeline stage.
SELECT
    code,
    severity,
    stage,
    COUNT(*) AS total_findings,
    ROUND(AVG(risk_score), 1) AS avg_risk_score,
    MAX(risk_score) AS max_risk_score,
    ROUND(SUM(amount_delta), 2) AS exposure_inr
FROM findings
GROUP BY code, severity, stage
ORDER BY max_risk_score DESC, total_findings DESC;
