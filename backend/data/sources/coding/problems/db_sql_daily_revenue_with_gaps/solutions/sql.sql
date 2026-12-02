WITH RECURSIVE days(day) AS (
  SELECT start_day FROM report_window
  UNION ALL
  SELECT date(d.day, '+1 day')
  FROM days AS d, report_window AS w
  WHERE d.day < w.end_day
)
SELECT d.day,
       COUNT(o.order_id) AS orders,
       ROUND(COALESCE(SUM(o.amount), 0), 2) AS revenue
FROM days AS d
LEFT JOIN orders AS o
  ON date(o.ordered_at) = d.day AND o.status <> 'cancelled'
GROUP BY d.day
ORDER BY d.day;
