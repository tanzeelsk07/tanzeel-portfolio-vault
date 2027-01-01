-- Daily gross, refund, and net INR cashflow across settled UPI transactions.
SELECT
    SUBSTR(tx_date, 1, 10) AS tx_day,
    institution,
    ROUND(SUM(CASE WHEN tx_type IN ('REFUND', 'CHARGEBACK', 'REVERSAL') THEN 0 ELSE amount END), 2) AS gross_inr,
    ROUND(SUM(CASE WHEN tx_type IN ('REFUND', 'CHARGEBACK', 'REVERSAL') THEN amount ELSE 0 END), 2) AS refund_inr,
    ROUND(SUM(CASE WHEN tx_type IN ('REFUND', 'CHARGEBACK', 'REVERSAL') THEN -amount ELSE amount END), 2) AS net_inr,
    COUNT(*) AS tx_count
FROM upi_tx
WHERE status IN ('COMPLETED', 'SETTLED', 'SUCCESS')
GROUP BY tx_day, institution
ORDER BY tx_day DESC, net_inr DESC;
