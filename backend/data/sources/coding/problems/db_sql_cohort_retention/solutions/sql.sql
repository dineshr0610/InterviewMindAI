WITH cohorts AS (
  SELECT user_id,
         strftime('%Y-%m', signup_date) AS cohort_month,
         strftime('%Y-%m', date(signup_date, 'start of month', '+1 month')) AS next_month
  FROM users
)
SELECT c.cohort_month,
       COUNT(*) AS cohort_size,
       SUM(CASE WHEN EXISTS (SELECT 1 FROM activity AS a
                             WHERE a.user_id = c.user_id
                               AND strftime('%Y-%m', a.active_date) = c.next_month) THEN 1 ELSE 0 END) AS retained_m1,
       ROUND(100.0 * SUM(CASE WHEN EXISTS (SELECT 1 FROM activity AS a
                                           WHERE a.user_id = c.user_id
                                             AND strftime('%Y-%m', a.active_date) = c.next_month) THEN 1 ELSE 0 END) / COUNT(*), 1) AS retention_pct
FROM cohorts AS c
GROUP BY c.cohort_month
ORDER BY c.cohort_month;
