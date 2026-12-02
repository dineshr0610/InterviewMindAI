WITH live AS (
  SELECT category, price,
         ROW_NUMBER() OVER (PARTITION BY category ORDER BY price, product_id) AS rn,
         COUNT(*) OVER (PARTITION BY category) AS n
  FROM products
  WHERE discontinued = 0
), medians AS (
  SELECT category, MAX(n) AS products, AVG(price) AS median_price
  FROM live
  WHERE rn IN ((n + 1) / 2, (n + 2) / 2)
  GROUP BY category
)
SELECT m.category, m.products, ROUND(m.median_price, 2) AS median_price,
       (SELECT COUNT(*) FROM products AS p
        WHERE p.category = m.category AND p.discontinued = 0 AND p.price > m.median_price) AS above_median
FROM medians AS m;
