SELECT invoice_no, payer, amount, paid_on, reference,
       MIN(row_id) AS keep_row_id,
       COUNT(*) - 1 AS extra_copies
FROM staging_payments
GROUP BY invoice_no, payer, amount, paid_on, reference
HAVING COUNT(*) > 1;
