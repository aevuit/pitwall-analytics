-- DQ3. Порушення регламенту: з 2010 р. очки в гонці отримують лише фінішери P1–P10.
SELECT ra.year,
       ra.name                         AS race,
       d.forename || ' ' || d.surname  AS driver,
       r.position,
       r.points
FROM results r
JOIN races   ra ON ra.race_id  = r.race_id
JOIN drivers d  ON d.driver_id = r.driver_id
WHERE ra.year >= 2010
  AND r.points > 0
  AND (r.position IS NULL OR r.position > 10)
ORDER BY ra.year, ra.round
