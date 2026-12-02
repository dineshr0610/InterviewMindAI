WITH done AS (
  SELECT courier_id, region, CASE WHEN delivered_at <= promised_at THEN 1 ELSE 0 END AS on_time
  FROM deliveries
  WHERE delivered_at IS NOT NULL
), by_region AS (
  SELECT courier_id, region, COUNT(*) AS n, 100.0 * SUM(on_time) / COUNT(*) AS pct
  FROM done
  GROUP BY courier_id, region
), worst AS (
  SELECT courier_id, region, pct,
         ROW_NUMBER() OVER (PARTITION BY courier_id ORDER BY pct, region) AS rn
  FROM by_region
  WHERE n >= 2
)
SELECT d.courier_id,
       COUNT(*) AS delivered,
       ROUND(100.0 * SUM(d.on_time) / COUNT(*), 1) AS on_time_pct,
       w.region AS worst_region,
       ROUND(w.pct, 1) AS worst_region_pct
FROM done AS d
LEFT JOIN worst AS w ON w.courier_id = d.courier_id AND w.rn = 1
GROUP BY d.courier_id, w.region, w.pct;
