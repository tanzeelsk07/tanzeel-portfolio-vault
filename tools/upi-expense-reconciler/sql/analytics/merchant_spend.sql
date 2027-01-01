-- Top merchants ranked by settled debit INR volume with ticket-size distribution.
SELECT
    merchant,
    category,
    COUNT(*) AS tx_count,
    ROUND(SUM(amount), 2) AS total_inr,
    ROUND(AVG(amount), 2) AS avg_ticket_inr,
    ROUND(MIN(amount), 2) AS min_ticket_inr,
    ROUND(MAX(amount), 2) AS max_ticket_inr
FROM upi_tx
WHERE status IN ('COMPLETED', 'SETTLED', 'SUCCESS')
  AND tx_type = 'DEBIT'
GROUP BY merchant, category
ORDER BY total_inr DESC
LIMIT 50;
