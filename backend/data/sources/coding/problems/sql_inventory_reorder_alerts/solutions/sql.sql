WITH stock AS (
  SELECT p.product_id, p.sku, p.reorder_level,
         COALESCE(SUM(CASE m.movement_type WHEN 'shipment' THEN -m.quantity ELSE m.quantity END), 0) AS on_hand
  FROM products AS p
  LEFT JOIN stock_movements AS m ON m.product_id = p.product_id
  GROUP BY p.product_id, p.sku, p.reorder_level
)
SELECT sku, on_hand, reorder_level, reorder_level - on_hand AS shortfall
FROM stock
WHERE on_hand < reorder_level
ORDER BY shortfall DESC, sku ASC
