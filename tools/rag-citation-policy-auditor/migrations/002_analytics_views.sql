CREATE VIEW IF NOT EXISTS v_daily_compliance_trends AS
SELECT
    substr(created_at, 1, 10) AS day,
    language,
    COUNT(*) AS runs,
    ROUND(AVG(grounded_pct), 2) AS avg_grounded_pct,
    SUM(policy_blocks) AS total_blocks,
    SUM(policy_warnings) AS total_warnings
FROM audit_runs
GROUP BY substr(created_at, 1, 10), language
ORDER BY day DESC, language ASC;

CREATE VIEW IF NOT EXISTS v_verdict_distribution AS
SELECT
    language,
    verdict,
    COUNT(*) AS total,
    ROUND(AVG(combined_score), 4) AS avg_score
FROM claim_verdicts
GROUP BY language, verdict
ORDER BY language ASC, total DESC;
