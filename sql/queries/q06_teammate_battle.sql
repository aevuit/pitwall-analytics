-- Q6. Дуель з напарником: як часто пілот фінішує попереду партнера по команді.
-- Таблиці: results (self-join), races, drivers, constructors. Параметри: :year, :min_races
SELECT d.forename || ' ' || d.surname                                   AS driver,
       c.name                                                           AS constructor,
       COUNT(*)                                                         AS head_to_head_races,
       SUM(CASE WHEN r1.position_order < r2.position_order THEN 1 ELSE 0 END) AS ahead_of_teammate,
       ROUND(CAST(100.0 * SUM(CASE WHEN r1.position_order < r2.position_order THEN 1 ELSE 0 END)
                  / COUNT(*) AS NUMERIC), 1)                            AS ahead_pct,
       SUM(r1.points)                                                   AS points,
       SUM(r2.points)                                                   AS teammate_points
FROM results r1
JOIN results r2       ON r2.race_id = r1.race_id
                     AND r2.constructor_id = r1.constructor_id
                     AND r2.driver_id <> r1.driver_id
JOIN races        ra  ON ra.race_id       = r1.race_id
JOIN drivers      d   ON d.driver_id      = r1.driver_id
JOIN constructors c   ON c.constructor_id = r1.constructor_id
WHERE ra.year = :year
GROUP BY d.driver_id, d.forename, d.surname, c.constructor_id, c.name
HAVING COUNT(*) >= :min_races
ORDER BY constructor, ahead_pct DESC
