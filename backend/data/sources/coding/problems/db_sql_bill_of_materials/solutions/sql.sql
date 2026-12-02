WITH RECURSIVE need(part_id, units) AS (
  SELECT part_id, units FROM build_orders
  UNION ALL
  SELECT b.child_id, n.units * b.qty
  FROM need AS n
  JOIN bom AS b ON b.parent_id = n.part_id
)
SELECT n.part_id, p.name, SUM(n.units) AS total_units
FROM need AS n
JOIN parts AS p ON p.part_id = n.part_id
WHERE p.is_raw = 1
GROUP BY n.part_id, p.name
ORDER BY n.part_id;
