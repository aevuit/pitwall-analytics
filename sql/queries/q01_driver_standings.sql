-- Q1. Підсумки сезону по пілотах: старти, очки, перемоги, подіуми, сходи, офіційне місце в чемпіонаті.
-- Таблиці: results, races, drivers, constructors, driver_standings. Параметри: :year
SELECT d.driver_id,
       d.forename || ' ' || d.surname                       AS driver,
       d.nationality,
       (SELECT c2.name
          FROM results r2
          JOIN races ra2        ON ra2.race_id = r2.race_id
          JOIN constructors c2  ON c2.constructor_id = r2.constructor_id
         WHERE r2.driver_id = d.driver_id AND ra2.year = :year
         ORDER BY ra2.round DESC
         LIMIT 1)                                           AS constructor,
       COUNT(*)                                             AS starts,
       SUM(r.points)                                        AS race_points,
       SUM(CASE WHEN r.position = 1  THEN 1 ELSE 0 END)     AS wins,
       SUM(CASE WHEN r.position <= 3 THEN 1 ELSE 0 END)     AS podiums,
       SUM(CASE WHEN r.position IS NULL THEN 1 ELSE 0 END)  AS dnf,
       ds.points                                            AS championship_points,
       ds.position                                          AS championship_position
FROM results r
JOIN races   ra ON ra.race_id   = r.race_id
JOIN drivers d  ON d.driver_id  = r.driver_id
LEFT JOIN driver_standings ds
       ON ds.driver_id = d.driver_id
      AND ds.race_id = (SELECT ra3.race_id
                          FROM races ra3
                          JOIN driver_standings x ON x.race_id = ra3.race_id
                         WHERE ra3.year = :year
                         ORDER BY ra3.round DESC
                         LIMIT 1)
WHERE ra.year = :year
GROUP BY d.driver_id, d.forename, d.surname, d.nationality, ds.points, ds.position
ORDER BY CASE WHEN ds.position IS NULL THEN 1 ELSE 0 END, ds.position, race_points DESC
