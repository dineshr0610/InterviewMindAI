WITH RECURSIVE tree (employee_id, full_name, depth, chain) AS (
  SELECT employee_id, full_name, 0, full_name
  FROM employees
  WHERE manager_id IS NULL
  UNION ALL
  SELECT e.employee_id, e.full_name, t.depth + 1, t.chain || ' > ' || e.full_name
  FROM employees AS e
  JOIN tree AS t ON e.manager_id = t.employee_id
)
SELECT employee_id, full_name, depth, chain FROM tree
