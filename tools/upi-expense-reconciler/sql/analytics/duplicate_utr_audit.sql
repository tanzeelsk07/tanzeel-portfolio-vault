-- Duplicate UTR/RRN audit query detecting shared bank references across distinct transactions.
SELECT
    ref_id,
    COUNT(*) AS occurrences,
    ROUND(SUM(amount), 2) AS total_amount_inr,
    MIN(tx_date) AS first_seen,
    MAX(tx_date) AS last_seen
FROM upi_tx
WHERE ref_id <> ''
GROUP BY ref_id
HAVING COUNT(*) > 1
ORDER BY occurrences DESC, total_amount_inr DESC;
