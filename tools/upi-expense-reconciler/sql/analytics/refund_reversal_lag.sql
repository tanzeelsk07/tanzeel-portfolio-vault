-- Refund & chargeback volume grouped by merchant and category.
SELECT
    merchant,
    category,
    tx_type,
    COUNT(*) AS refund_count,
    ROUND(SUM(amount), 2) AS total_refund_inr,
    ROUND(AVG(amount), 2) AS avg_refund_inr
FROM upi_tx
WHERE tx_type IN ('REFUND', 'CHARGEBACK', 'REVERSAL')
GROUP BY merchant, category, tx_type
ORDER BY total_refund_inr DESC;
