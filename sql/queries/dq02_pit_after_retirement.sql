-- DQ2. Порушення бізнес-правила: піт-стоп на колі, яке пілот не проїхав
-- (номер кола зупинки більший за кількість пройдених кіл).
SELECT ra.year,
       ra.name                         AS race,
       d.forename || ' ' || d.surname  AS driver,
       p.stop,
       p.lap                           AS pit_lap,
       r.laps                          AS laps_completed
FROM pit_stops p
JOIN results r  ON r.race_id = p.race_id AND r.driver_id = p.driver_id
JOIN races   ra ON ra.race_id  = p.race_id
JOIN drivers d  ON d.driver_id = p.driver_id
WHERE p.lap > r.laps + 1
ORDER BY ra.year, ra.name
