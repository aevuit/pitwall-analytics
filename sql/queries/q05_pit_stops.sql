-- Q5. Швидкість піт-стопів команд у сезоні порівняно із середнім по пелотону.
-- Час = проїзд піт-лейну (мс); зупинки довші за 60 с (червоні прапори, ремонт) відкинуто.
-- Таблиці: pit_stops, races, results, constructors. Параметри: :year
SELECT c.name                                                    AS constructor,
       COUNT(*)                                                  AS pit_stops,
       ROUND(CAST(AVG(p.milliseconds) / 1000.0 AS NUMERIC), 3)   AS avg_pit_s,
       ROUND(CAST(MIN(p.milliseconds) / 1000.0 AS NUMERIC), 3)   AS best_pit_s,
       ROUND(CAST((AVG(p.milliseconds) -
             (SELECT AVG(p2.milliseconds)
                FROM pit_stops p2
                JOIN races r2 ON r2.race_id = p2.race_id
               WHERE r2.year = :year AND p2.milliseconds < 60000)) / 1000.0 AS NUMERIC), 3)
                                                                 AS diff_vs_field_s
FROM pit_stops p
JOIN races        ra ON ra.race_id = p.race_id
JOIN results      r  ON r.race_id  = p.race_id AND r.driver_id = p.driver_id
JOIN constructors c  ON c.constructor_id = r.constructor_id
WHERE ra.year = :year
  AND p.milliseconds < 60000
GROUP BY c.constructor_id, c.name
HAVING COUNT(*) >= 10
ORDER BY avg_pit_s
