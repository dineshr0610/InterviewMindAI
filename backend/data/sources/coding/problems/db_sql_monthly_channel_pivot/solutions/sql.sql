SELECT strftime('%Y-%m', sold_on) AS month,
       ROUND(SUM(CASE WHEN channel = 'web' THEN amount ELSE 0 END), 2) AS web,
       ROUND(SUM(CASE WHEN channel = 'app' THEN amount ELSE 0 END), 2) AS app,
       ROUND(SUM(CASE WHEN channel = 'store' THEN amount ELSE 0 END), 2) AS store,
       ROUND(SUM(amount), 2) AS total
FROM sales
GROUP BY strftime('%Y-%m', sold_on)
ORDER BY month;
