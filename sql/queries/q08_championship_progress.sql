-- Q8. Динаміка чемпіонату: накопичені очки після кожного етапу для топ-N пілотів сезону.
-- Таблиці: driver_standings, races, drivers. Параметри: :year, :top
SELECT ra.round,
       ra.name                          AS race,
       d.code,
       d.forename || ' ' || d.surname   AS driver,
       ds.points,
       ds.position,
       ds.wins
FROM driver_standings ds
JOIN races   ra ON ra.race_id  = ds.race_id
JOIN drivers d  ON d.driver_id = ds.driver_id
WHERE ra.year = :year
  AND ds.driver_id IN (
        SELECT ds2.driver_id
          FROM driver_standings ds2
         WHERE ds2.position <= :top
           AND ds2.race_id = (SELECT ra3.race_id
                                FROM races ra3
                                JOIN driver_standings x ON x.race_id = ra3.race_id
                               WHERE ra3.year = :year
                               ORDER BY ra3.round DESC
                               LIMIT 1))
ORDER BY ra.round, ds.position
