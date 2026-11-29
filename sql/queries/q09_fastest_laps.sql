-- Q9. Найшвидше гоночне коло на кожній трасі за період і хто його проїхав.
-- Таблиці: lap_times (підзапит з агрегуванням), races, circuits, drivers. Параметри: :from_year
SELECT ci.name                                       AS circuit,
       ci.country,
       b.races,
       ra.year,
       d.forename || ' ' || d.surname                AS driver,
       ROUND(CAST(lt.milliseconds / 1000.0 AS NUMERIC), 3) AS best_lap_s,
       ROUND(CAST(b.avg_ms / 1000.0 AS NUMERIC), 3)  AS avg_lap_s
FROM (SELECT ra0.circuit_id,
             MIN(lt0.milliseconds)              AS best_ms,
             AVG(lt0.milliseconds)              AS avg_ms,
             COUNT(DISTINCT ra0.race_id)        AS races
        FROM lap_times lt0
        JOIN races ra0 ON ra0.race_id = lt0.race_id
       WHERE ra0.year >= :from_year
       GROUP BY ra0.circuit_id) b
JOIN races     ra ON ra.circuit_id = b.circuit_id AND ra.year >= :from_year
JOIN lap_times lt ON lt.race_id = ra.race_id AND lt.milliseconds = b.best_ms
JOIN circuits  ci ON ci.circuit_id = ra.circuit_id
JOIN drivers   d  ON d.driver_id = lt.driver_id
ORDER BY best_lap_s
