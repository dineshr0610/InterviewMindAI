SELECT k.kit_name, ol.customer_id
FROM kit_items AS k
JOIN order_lines AS ol ON ol.product_id = k.product_id
GROUP BY k.kit_name, ol.customer_id
HAVING COUNT(DISTINCT k.product_id) = (SELECT COUNT(*) FROM kit_items AS k2 WHERE k2.kit_name = k.kit_name);
