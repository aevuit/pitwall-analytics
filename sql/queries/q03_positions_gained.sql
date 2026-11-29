-- Q3. Хто найкраще відіграє позиції від старту до фінішу (кандидати для фентезі-ліги).
-- Таблиці: results, races, drivers, constructors. Параметри: :year, :min_starts
SELECT d.forename || ' ' || d.surname                          AS driver,
       MAX(c.name)                                             AS constructor,
       COUNT(*)                                                AS classified_starts,
       ROUND(CAST(AVG(1.0 * r.grid) AS NUMERIC), 2)            AS avg_grid,
       ROUND(CAST(AVG(1.0 * r.position) AS NUMERIC), 2)        AS avg_finish,
       ROUND(CAST(AVG(1.0 * (r.grid - r.position)) AS NUMERIC), 2) AS avg_positions_gained,
       MAX(r.grid - r.position)                                AS best_gain
FROM results r
JOIN races        ra ON ra.race_id       = r.race_id
JOIN drivers      d  ON d.driver_id      = r.driver_id
JOIN constructors c  ON c.constructor_id = r.constructor_id
WHERE ra.year = :year
  AND r.grid > 0
  AND r.position IS NOT NULL
GROUP BY d.driver_id, d.forename, d.surname
HAVING COUNT(*) >= :min_starts
ORDER BY avg_positions_gained DESC
