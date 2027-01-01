-- Monthly category spend cohorts with share-of-wallet percentages.
WITH monthly_cat AS (
    SELECT
        month,
        category,
        COUNT(*) AS tx_count,
        ROUND(SUM(amount), 2) AS spend_inr
    FROM upi_tx
    WHERE status IN ('COMPLETED', 'SETTLED', 'SUCCESS')
      AND tx_type = 'DEBIT'
    GROUP BY month, category
),
monthly_tot AS (
    SELECT month, SUM(spend_inr) AS total_month_inr
    FROM monthly_cat
    GROUP BY month
)
SELECT
    c.month,
    c.category,
    c.tx_count,
    c.spend_inr,
    ROUND(100.0 * c.spend_inr / NULLIF(t.total_month_inr, 0), 2) AS wallet_share_pct
FROM monthly_cat c
JOIN monthly_tot t ON c.month = t.month
ORDER BY c.month, c.spend_inr DESC;
