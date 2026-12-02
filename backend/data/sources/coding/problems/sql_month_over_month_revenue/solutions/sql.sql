WITH monthly AS (
  SELECT strftime('%Y-%m', ordered_at) AS month, SUM(amount) AS revenue
  FROM orders
  WHERE status <> 'refunded'
  GROUP BY strftime('%Y-%m', ordered_at)
), with_prev AS (
  SELECT month, revenue, LAG(revenue) OVER (ORDER BY month) AS prev_revenue
  FROM monthly
)
SELECT month,
       ROUND(revenue, 2) AS revenue,
       ROUND(prev_revenue, 2) AS prev_revenue,
       ROUND(100.0 * (revenue - prev_revenue) / prev_revenue, 2) AS pct_change
FROM with_prev
ORDER BY month
