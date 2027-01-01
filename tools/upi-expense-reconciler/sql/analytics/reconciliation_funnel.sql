-- Reconciliation funnel summarizing matched volume by match mechanism.
SELECT
    match_type,
    COUNT(*) AS link_count,
    ROUND(AVG(confidence), 4) AS avg_confidence,
    ROUND(SUM(amount_upi), 2) AS upi_inr,
    ROUND(SUM(amount_bank), 2) AS bank_inr,
    ROUND(AVG(settlement_lag_hours), 2) AS avg_lag_hours
FROM match_links
GROUP BY match_type
ORDER BY link_count DESC;
