SELECT DISTINCT account_id,
       FIRST_VALUE(plan) OVER w AS first_plan,
       LAST_VALUE(plan) OVER w AS current_plan,
       COUNT(*) OVER w AS changes,
       ROUND(LAST_VALUE(monthly_price) OVER w - FIRST_VALUE(monthly_price) OVER w, 2) AS price_delta
FROM plan_changes
WINDOW w AS (PARTITION BY account_id ORDER BY changed_on, change_id
             ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING);
