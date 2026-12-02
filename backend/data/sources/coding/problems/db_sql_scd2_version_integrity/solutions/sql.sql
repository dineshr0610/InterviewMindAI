WITH ordered AS (
  SELECT product_sk, product_id, valid_from, valid_to,
         LEAD(valid_from) OVER (PARTITION BY product_id ORDER BY valid_from, product_sk) AS next_from
  FROM dim_product_scd
)
SELECT product_id, 'empty_range' AS issue, product_sk
FROM ordered WHERE valid_to IS NOT NULL AND valid_to <= valid_from
UNION ALL
SELECT product_id, 'overlap', product_sk
FROM ordered WHERE next_from IS NOT NULL AND (valid_to IS NULL OR valid_to > next_from)
UNION ALL
SELECT product_id, 'gap', product_sk
FROM ordered WHERE next_from IS NOT NULL AND valid_to < next_from
UNION ALL
SELECT product_id, 'no_current', NULL
FROM dim_product_scd
GROUP BY product_id
HAVING SUM(valid_to IS NULL) = 0;
