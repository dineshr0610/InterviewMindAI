SELECT payment_id, customer_id, paid_on, amount_cents,
       SUM(amount_cents) OVER (
         PARTITION BY customer_id
         ORDER BY paid_on, payment_id
         ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
       ) AS running_total_cents
FROM payments
