SELECT employee_id,
       department,
       salary,
       ROUND(100 * PERCENT_RANK() OVER (PARTITION BY department ORDER BY salary), 1) AS salary_percentile
FROM employees
WHERE salary IS NOT NULL;
