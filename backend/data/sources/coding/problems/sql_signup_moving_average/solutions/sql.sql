SELECT day, signups,
       ROUND(AVG(signups) OVER (
         ORDER BY julianday(day)
         RANGE BETWEEN 2 PRECEDING AND CURRENT ROW
       ), 2) AS avg_3d
FROM daily_signups
ORDER BY day
