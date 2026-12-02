SELECT d.full_name,
       COUNT(*) AS decided,
       SUM(CASE WHEN a.status = 'no_show' THEN 1 ELSE 0 END) AS no_shows,
       ROUND(100.0 * SUM(CASE WHEN a.status = 'no_show' THEN 1 ELSE 0 END) / COUNT(*), 1) AS no_show_pct
FROM doctors AS d
JOIN appointments AS a ON a.doctor_id = d.doctor_id
WHERE a.status IN ('completed', 'no_show')
GROUP BY d.doctor_id, d.full_name
HAVING COUNT(*) >= 3
ORDER BY no_show_pct DESC, d.full_name ASC;
