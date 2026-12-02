SELECT a.account_id, a.name
FROM accounts AS a
WHERE a.plan = 'enterprise'
  AND NOT EXISTS (
    SELECT 1 FROM tickets AS t
    WHERE t.account_id = a.account_id AND t.status IN ('open', 'pending')
  );
