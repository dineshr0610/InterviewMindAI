SELECT customer_id,
       COUNT(*) AS completed_orders,
       ROUND(SUM(amount), 2) AS completed_total
FROM orders
WHERE status = 'completed'
GROUP BY customer_id
HAVING COUNT(*) >= 2 AND ROUND(SUM(amount), 2) >= 500
