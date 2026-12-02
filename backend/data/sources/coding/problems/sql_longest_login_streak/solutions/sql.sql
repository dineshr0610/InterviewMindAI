WITH days AS (
  SELECT DISTINCT user_id, date(logged_in_at) AS d
  FROM logins
), islands AS (
  SELECT user_id,
         julianday(d) - ROW_NUMBER() OVER (PARTITION BY user_id ORDER BY d) AS grp
  FROM days
), runs AS (
  SELECT user_id, COUNT(*) AS run_length
  FROM islands
  GROUP BY user_id, grp
)
SELECT user_id, MAX(run_length) AS longest_streak
FROM runs
GROUP BY user_id
