-- DuckDB Unit Economics waterfall (Net Revenue, CM1, CM2, CM3) by channel
SELECT
  channel,
  COUNT(*) AS orders,
  ROUND(SUM(CASE WHEN refunded = 0 THEN gross_revenue_inr ELSE 0 END), 2) AS net_revenue_inr,
  ROUND(SUM(CASE WHEN refunded = 0 THEN gross_revenue_inr - cogs_inr ELSE 0 END), 2) AS cm1_inr,
  ROUND(SUM(CASE WHEN refunded = 0 THEN gross_revenue_inr - cogs_inr - shipping_inr - payment_fee_inr ELSE 0 END), 2) AS cm2_inr,
  ROUND(SUM(CASE WHEN refunded = 0 THEN gross_revenue_inr - cogs_inr - shipping_inr - payment_fee_inr - marketing_spend_inr ELSE -marketing_spend_inr END), 2) AS cm3_inr
FROM orders
GROUP BY channel
ORDER BY net_revenue_inr DESC;
