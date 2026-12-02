WITH ranked AS (
  SELECT customer_id, street, city, updated_at,
         ROW_NUMBER() OVER (PARTITION BY customer_id ORDER BY updated_at DESC, record_id DESC) AS rn
  FROM address_history
)
SELECT customer_id, street, city, updated_at FROM ranked WHERE rn = 1
