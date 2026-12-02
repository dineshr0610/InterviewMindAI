SELECT d.year, s.region, p.category,
       COUNT(DISTINCT f.store_key) AS stores,
       SUM(f.quantity) AS units,
       ROUND(SUM(f.net_amount), 2) AS revenue
FROM fact_sales AS f
JOIN dim_date AS d ON d.date_key = f.date_key
JOIN dim_product AS p ON p.product_key = f.product_key
JOIN dim_store AS s ON s.store_key = f.store_key
GROUP BY d.year, s.region, p.category
HAVING COUNT(DISTINCT f.store_key) >= 2
ORDER BY d.year, s.region, p.category;
