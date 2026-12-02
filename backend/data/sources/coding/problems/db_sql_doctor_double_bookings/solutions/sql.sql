SELECT a.doctor_id,
       a.appointment_id AS first_id,
       b.appointment_id AS second_id,
       CAST(ROUND((julianday(MIN(a.end_at, b.end_at)) - julianday(MAX(a.start_at, b.start_at))) * 1440) AS INTEGER) AS overlap_minutes
FROM appointments AS a
JOIN appointments AS b
  ON b.doctor_id = a.doctor_id
 AND a.appointment_id < b.appointment_id
 AND a.start_at < b.end_at
 AND b.start_at < a.end_at
WHERE a.status = 'booked' AND b.status = 'booked';
