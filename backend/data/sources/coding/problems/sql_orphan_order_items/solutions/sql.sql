SELECT oi.item_id,
       CASE
         WHEN o.order_id IS NULL AND p.product_id IS NULL THEN 'missing_both'
         WHEN o.order_id IS NULL THEN 'missing_order'
         ELSE 'missing_product'
       END AS problem
FROM order_items AS oi
LEFT JOIN orders AS o ON o.order_id = oi.order_id
LEFT JOIN products AS p ON p.product_id = oi.product_id
WHERE o.order_id IS NULL OR p.product_id IS NULL
