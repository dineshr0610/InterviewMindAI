WITH totals AS (
  SELECT p.product_id, p.name, p.category, COALESCE(SUM(oi.quantity), 0) AS units_sold
  FROM products AS p
  LEFT JOIN order_items AS oi ON oi.product_id = p.product_id
  GROUP BY p.product_id, p.name, p.category
), ranked AS (
  SELECT category, name, units_sold,
         ROW_NUMBER() OVER (PARTITION BY category ORDER BY units_sold DESC, product_id ASC) AS position
  FROM totals
)
SELECT category, name, units_sold, position FROM ranked WHERE position <= 2
