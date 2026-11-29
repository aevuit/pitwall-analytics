-- DQ1. Дублікати: більше одного рядка результату для пари (гонка, пілот).
-- У 1950-х це може бути легальна «передача машини», тому рядки перевіряє аналітик.
SELECT r.race_id,
       ra.year,
       ra.name                         AS race,
       d.forename || ' ' || d.surname  AS driver,
       COUNT(*)                        AS rows_count
FROM results r
JOIN races   ra ON ra.race_id  = r.race_id
JOIN drivers d  ON d.driver_id = r.driver_id
GROUP BY r.race_id, ra.year, ra.name, d.driver_id, d.forename, d.surname
HAVING COUNT(*) > 1
ORDER BY ra.year, r.race_id
