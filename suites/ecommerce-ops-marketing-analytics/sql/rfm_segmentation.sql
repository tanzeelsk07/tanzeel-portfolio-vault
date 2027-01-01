-- DuckDB RFM Segmentation using NTILE quintiles across recency, frequency, and monetary value
WITH customer_agg AS (
  SELECT
    customer_id,
    MAX(order_month) AS last_order_month,
    COUNT(*) AS frequency,
    ROUND(SUM(CASE WHEN refunded = 0 THEN gross_revenue_inr ELSE 0 END), 2) AS monetary
  FROM orders
  GROUP BY customer_id
),
scored AS (
  SELECT
    customer_id,
    frequency,
    monetary,
    NTILE(5) OVER (ORDER BY last_order_month ASC) AS r_score,
    NTILE(5) OVER (ORDER BY frequency ASC) AS f_score,
    NTILE(5) OVER (ORDER BY monetary ASC) AS m_score
  FROM customer_agg
)
SELECT
  CASE
    WHEN r_score >= 4 AND f_score >= 4 THEN 'Champions'
    WHEN r_score >= 3 AND f_score >= 3 THEN 'Loyal'
    WHEN r_score <= 2 AND f_score >= 3 THEN 'At_Risk'
    WHEN r_score <= 2 AND f_score <= 2 THEN 'Hibernating'
    ELSE 'Potential'
  END AS segment,
  COUNT(*) AS customers,
  ROUND(AVG(monetary), 2) AS avg_monetary_inr,
  ROUND(SUM(monetary), 2) AS total_revenue_inr
FROM scored
GROUP BY segment
ORDER BY total_revenue_inr DESC;
