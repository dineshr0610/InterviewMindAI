WITH seq AS (
  SELECT service, checked_at, status,
         ROW_NUMBER() OVER (PARTITION BY service ORDER BY checked_at) AS rn_all,
         ROW_NUMBER() OVER (PARTITION BY service, status ORDER BY checked_at) AS rn_status
  FROM health_checks
), islands AS (
  SELECT service, MIN(checked_at) AS started_at, MAX(checked_at) AS last_down_at, COUNT(*) AS failed_checks
  FROM seq
  WHERE status = 'down'
  GROUP BY service, rn_all - rn_status
)
SELECT i.service, i.started_at,
       (SELECT MIN(h.checked_at) FROM health_checks AS h
        WHERE h.service = i.service AND h.checked_at > i.last_down_at) AS recovered_at,
       i.failed_checks
FROM islands AS i
WHERE i.failed_checks >= 2
ORDER BY i.service, i.started_at;
