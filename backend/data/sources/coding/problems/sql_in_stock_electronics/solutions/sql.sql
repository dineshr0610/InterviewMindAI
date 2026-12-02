SELECT product_id, name, price
FROM products
WHERE category = 'electronics'
  AND is_active = 1
  AND stock > 0
  AND price <= 1000
ORDER BY price DESC, name ASC
