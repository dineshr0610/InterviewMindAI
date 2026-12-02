SELECT warehouse, shipment_id,
       SUM(units) OVER (PARTITION BY warehouse ORDER BY shipped_on, shipment_id
                        ROWS BETWEEN 2 PRECEDING AND CURRENT ROW) AS rolling_3_units,
       ROUND(AVG(units) OVER (PARTITION BY warehouse ORDER BY shipped_on, shipment_id
                              ROWS BETWEEN 3 PRECEDING AND 1 PRECEDING), 2) AS prev_3_avg
FROM shipments;
