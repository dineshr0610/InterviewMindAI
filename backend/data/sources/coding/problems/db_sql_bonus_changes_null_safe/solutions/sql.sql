SELECT o.employee_id, o.bonus AS old_bonus, n.bonus AS new_bonus
FROM bonus_2025 AS o
JOIN bonus_2026 AS n ON n.employee_id = o.employee_id
WHERE o.bonus IS NOT n.bonus;
