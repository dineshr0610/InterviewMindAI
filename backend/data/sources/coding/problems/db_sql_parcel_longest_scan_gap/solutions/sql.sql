WITH ordered AS (
  SELECT scan_id, parcel_id, facility, scanned_at,
         LEAD(scanned_at) OVER (PARTITION BY parcel_id ORDER BY scanned_at, scan_id) AS next_at
  FROM scans
), gaps AS (
  SELECT scan_id, parcel_id, facility, scanned_at,
         CAST(strftime('%s', next_at) AS INTEGER) - CAST(strftime('%s', scanned_at) AS INTEGER) AS gap_seconds
  FROM ordered
  WHERE next_at IS NOT NULL
), ranked AS (
  SELECT *, ROW_NUMBER() OVER (PARTITION BY parcel_id ORDER BY gap_seconds DESC, scanned_at, scan_id) AS rn
  FROM gaps
)
SELECT parcel_id, facility AS waited_at, scanned_at AS waited_from, ROUND(gap_seconds / 3600.0, 1) AS gap_hours
FROM ranked
WHERE rn = 1;
