SELECT LOWER(TRIM(email)) AS normalized_email,
       COUNT(*) AS records,
       MIN(patient_id) AS keep_patient_id
FROM patients
WHERE email IS NOT NULL AND TRIM(email) <> ''
GROUP BY LOWER(TRIM(email))
HAVING COUNT(*) >= 2;
