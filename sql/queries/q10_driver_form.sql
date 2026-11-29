-- Q10. Поточна форма: очки та середній фініш за останні N етапів сезону проти середнього за сезон.
-- Таблиці: results, races, drivers, constructors. Параметри: :year, :last_races
SELECT d.forename || ' ' || d.surname                              AS driver,
       MAX(c.name)                                                 AS constructor,
       COUNT(*)                                                    AS races,
       SUM(r.points)                                               AS points_last_n,
       ROUND(CAST(AVG(r.points) AS NUMERIC), 2)                    AS avg_points_last_n,
       ROUND(CAST(AVG(1.0 * r.position_order) AS NUMERIC), 2)      AS avg_finish_last_n,
       (SELECT ROUND(CAST(AVG(r3.points) AS NUMERIC), 2)
          FROM results r3
          JOIN races ra3 ON ra3.race_id = r3.race_id
         WHERE r3.driver_id = d.driver_id AND ra3.year = :year)    AS avg_points_season
FROM results r
JOIN races        ra ON ra.race_id       = r.race_id
JOIN drivers      d  ON d.driver_id      = r.driver_id
JOIN constructors c  ON c.constructor_id = r.constructor_id
WHERE ra.year = :year
  AND ra.round > (SELECT MAX(ra2.round) - :last_races
                    FROM races ra2
                    JOIN results x ON x.race_id = ra2.race_id
                   WHERE ra2.year = :year)
GROUP BY d.driver_id, d.forename, d.surname
HAVING SUM(r.points) > 0
ORDER BY points_last_n DESC
