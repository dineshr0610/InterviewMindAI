SELECT 'missing_email' AS check_name,
       (SELECT COUNT(*) FROM customers WHERE email IS NULL OR TRIM(email) = '') AS failing_rows
UNION ALL
SELECT 'duplicate_email',
       (SELECT COUNT(*) FROM customers AS c
        WHERE c.email IS NOT NULL AND TRIM(c.email) <> ''
          AND EXISTS (SELECT 1 FROM customers AS d
                      WHERE d.customer_id <> c.customer_id AND LOWER(TRIM(d.email)) = LOWER(TRIM(c.email))))
UNION ALL
SELECT 'orphan_order',
       (SELECT COUNT(*) FROM orders AS o
        WHERE o.customer_id IS NOT NULL
          AND NOT EXISTS (SELECT 1 FROM customers AS c WHERE c.customer_id = o.customer_id))
UNION ALL
SELECT 'missing_customer', (SELECT COUNT(*) FROM orders WHERE customer_id IS NULL)
UNION ALL
SELECT 'invalid_total', (SELECT COUNT(*) FROM orders WHERE total IS NULL OR total < 0)
UNION ALL
SELECT 'ship_before_order', (SELECT COUNT(*) FROM orders WHERE ship_date < order_date);
