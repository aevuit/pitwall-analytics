-- Q7. Вплив дощу: хто з пілотів відіграє більше позицій у дощових гонках, ніж у сухих.
-- «Дощова» гонка: опади за день >= :wet_mm (Open-Meteo).
-- Таблиці: results, races, race_weather, drivers. Параметри: :from_year, :wet_mm, :min_wet_races
SELECT t.driver,
       SUM(t.is_wet)                                                     AS wet_races,
       SUM(1 - t.is_wet)                                                 AS dry_races,
       ROUND(CAST(AVG(CASE WHEN t.is_wet = 1 THEN t.gained END) AS NUMERIC), 2) AS avg_gain_wet,
       ROUND(CAST(AVG(CASE WHEN t.is_wet = 0 THEN t.gained END) AS NUMERIC), 2) AS avg_gain_dry,
       ROUND(CAST(AVG(CASE WHEN t.is_wet = 1 THEN t.gained END)
                - AVG(CASE WHEN t.is_wet = 0 THEN t.gained END) AS NUMERIC), 2)  AS wet_advantage
FROM (SELECT d.driver_id,
             d.forename || ' ' || d.surname                              AS driver,
             CASE WHEN w.precipitation_mm >= :wet_mm THEN 1 ELSE 0 END   AS is_wet,
             1.0 * (r.grid - r.position_order)                           AS gained
        FROM results r
        JOIN races        ra ON ra.race_id  = r.race_id
        JOIN race_weather w  ON w.race_id   = r.race_id
        JOIN drivers      d  ON d.driver_id = r.driver_id
       WHERE ra.year >= :from_year
         AND r.grid > 0) t
GROUP BY t.driver_id, t.driver
HAVING SUM(t.is_wet) >= :min_wet_races
   AND SUM(1 - t.is_wet) >= :min_wet_races
ORDER BY wet_advantage DESC
