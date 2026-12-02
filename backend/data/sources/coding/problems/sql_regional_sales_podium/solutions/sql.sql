WITH totals AS (
  SELECT region, rep_name, SUM(amount) AS total_sales
  FROM sales
  GROUP BY region, rep_name
), ranked AS (
  SELECT region, rep_name, total_sales,
         RANK() OVER (PARTITION BY region ORDER BY total_sales DESC) AS region_rank
  FROM totals
)
SELECT region, rep_name, total_sales, region_rank FROM ranked WHERE region_rank <= 3
