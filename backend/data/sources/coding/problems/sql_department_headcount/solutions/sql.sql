SELECT d.name AS department_name,
       COUNT(e.employee_id) AS headcount,
       ROUND(AVG(e.salary), 2) AS avg_salary
FROM departments AS d
LEFT JOIN employees AS e
  ON e.department_id = d.department_id AND e.is_active = 1
GROUP BY d.department_id, d.name
