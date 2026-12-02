WITH s1 AS (
  SELECT user_id, MIN(event_time) AS t FROM funnel_events WHERE step = 'view' GROUP BY user_id
), s2 AS (
  SELECT e.user_id, MIN(e.event_time) AS t FROM funnel_events AS e JOIN s1 ON s1.user_id = e.user_id
  WHERE e.step = 'cart' AND e.event_time >= s1.t GROUP BY e.user_id
), s3 AS (
  SELECT e.user_id, MIN(e.event_time) AS t FROM funnel_events AS e JOIN s2 ON s2.user_id = e.user_id
  WHERE e.step = 'checkout' AND e.event_time >= s2.t GROUP BY e.user_id
), s4 AS (
  SELECT e.user_id, MIN(e.event_time) AS t FROM funnel_events AS e JOIN s3 ON s3.user_id = e.user_id
  WHERE e.step = 'purchase' AND e.event_time >= s3.t GROUP BY e.user_id
), counts AS (
  SELECT 1 AS step_no, 'view' AS step, (SELECT COUNT(*) FROM s1) AS users
  UNION ALL SELECT 2, 'cart', (SELECT COUNT(*) FROM s2)
  UNION ALL SELECT 3, 'checkout', (SELECT COUNT(*) FROM s3)
  UNION ALL SELECT 4, 'purchase', (SELECT COUNT(*) FROM s4)
)
SELECT step_no, step, users,
       CASE WHEN step_no = 1 OR LAG(users) OVER (ORDER BY step_no) = 0 THEN NULL
            ELSE ROUND(100.0 * users / LAG(users) OVER (ORDER BY step_no), 1) END AS pct_of_previous
FROM counts
ORDER BY step_no;
