WITH ordered AS (
  SELECT user_id, event_id, event_time,
         CAST(strftime('%s', event_time) AS INTEGER) AS ts,
         CAST(strftime('%s', LAG(event_time) OVER (PARTITION BY user_id ORDER BY event_time, event_id)) AS INTEGER) AS prev_ts
  FROM page_events
), flagged AS (
  SELECT *, CASE WHEN prev_ts IS NULL OR ts - prev_ts > 1800 THEN 1 ELSE 0 END AS is_new
  FROM ordered
), numbered AS (
  SELECT *, SUM(is_new) OVER (PARTITION BY user_id ORDER BY event_time, event_id
                              ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS session_no
  FROM flagged
)
SELECT user_id, session_no,
       MIN(event_time) AS started_at,
       MAX(event_time) AS ended_at,
       COUNT(*) AS events,
       MAX(ts) - MIN(ts) AS duration_seconds
FROM numbered
GROUP BY user_id, session_no
ORDER BY user_id, session_no;
