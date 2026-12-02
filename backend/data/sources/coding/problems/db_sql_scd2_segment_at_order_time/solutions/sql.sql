SELECT COALESCE(c.segment, 'unknown') AS segment,
       COUNT(*) AS orders,
       ROUND(SUM(o.amount), 2) AS revenue
FROM orders AS o
LEFT JOIN dim_customer AS c
  ON c.customer_id = o.customer_id
 AND o.order_date >= c.valid_from
 AND (c.valid_to IS NULL OR o.order_date < c.valid_to)
GROUP BY COALESCE(c.segment, 'unknown');
