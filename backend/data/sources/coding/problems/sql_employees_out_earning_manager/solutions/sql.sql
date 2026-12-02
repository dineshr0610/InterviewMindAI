SELECT e.full_name AS employee_name,
       e.salary AS employee_salary,
       m.full_name AS manager_name,
       m.salary AS manager_salary
FROM employees AS e
JOIN employees AS m ON m.employee_id = e.manager_id
WHERE e.salary > m.salary
