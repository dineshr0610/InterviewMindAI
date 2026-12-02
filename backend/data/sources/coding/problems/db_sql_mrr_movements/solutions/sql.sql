WITH RECURSIVE bounds AS (
  SELECT MIN(month) AS lo, MAX(month) AS hi FROM mrr_snapshots
), months(m) AS (
  SELECT strftime('%Y-%m', date(lo || '-01', '+1 month')) FROM bounds WHERE lo < hi
  UNION ALL
  SELECT strftime('%Y-%m', date(m || '-01', '+1 month')) FROM months, bounds WHERE m < hi
), pairs AS (
  SELECT mo.m, cur.mrr AS cur_mrr, prev.mrr AS prev_mrr
  FROM months AS mo
  JOIN mrr_snapshots AS cur ON cur.month = mo.m
  LEFT JOIN mrr_snapshots AS prev
    ON prev.account_id = cur.account_id
   AND prev.month = strftime('%Y-%m', date(mo.m || '-01', '-1 month'))
  UNION ALL
  SELECT mo.m, NULL, prev.mrr
  FROM months AS mo
  JOIN mrr_snapshots AS prev ON prev.month = strftime('%Y-%m', date(mo.m || '-01', '-1 month'))
  WHERE NOT EXISTS (SELECT 1 FROM mrr_snapshots AS c WHERE c.account_id = prev.account_id AND c.month = mo.m)
)
SELECT mo.m AS month,
       COALESCE(SUM(CASE WHEN p.prev_mrr IS NULL THEN p.cur_mrr END), 0) AS new_mrr,
       COALESCE(SUM(CASE WHEN p.cur_mrr > p.prev_mrr THEN p.cur_mrr - p.prev_mrr END), 0) AS expansion_mrr,
       COALESCE(SUM(CASE WHEN p.cur_mrr < p.prev_mrr THEN p.prev_mrr - p.cur_mrr END), 0) AS contraction_mrr,
       COALESCE(SUM(CASE WHEN p.cur_mrr IS NULL THEN p.prev_mrr END), 0) AS churned_mrr
FROM months AS mo
LEFT JOIN pairs AS p ON p.m = mo.m
GROUP BY mo.m
ORDER BY mo.m;
