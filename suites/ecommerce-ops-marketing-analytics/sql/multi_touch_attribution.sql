-- DuckDB Linear Multi-Touch Attribution across conversion journeys
WITH journey_len AS (
  SELECT journey_id, COUNT(*) AS n_touches
  FROM touchpoints
  GROUP BY journey_id
)
SELECT
  t.channel,
  ROUND(SUM(t.conversion_revenue_inr / j.n_touches), 2) AS linear_attributed_inr,
  COUNT(*) AS touch_count
FROM touchpoints t
JOIN journey_len j USING (journey_id)
GROUP BY t.channel
ORDER BY linear_attributed_inr DESC;
