SELECT e.employee_id, e.full_name, e.department, e.salary
FROM employees AS e
WHERE e.salary > (SELECT AVG(x.salary) FROM employees AS x WHERE x.department = e.department)
