WITH spend AS (
  SELECT customer_id, SUM(amount) AS total_spend
  FROM orders
  WHERE status = 'completed'
  GROUP BY customer_id
)
SELECT customer_id,
       ROUND(total_spend, 2) AS total_spend,
       NTILE(4) OVER (ORDER BY total_spend DESC, customer_id ASC) AS quartile
FROM spend;
