-- Q2. Надійність команд у сезоні: частка сходів і їх причини (технічні / аварії).
-- Таблиці: results, races, constructors, status. Параметри: :year, :min_starts
SELECT c.name                                                         AS constructor,
       COUNT(*)                                                       AS starts,
       SUM(CASE WHEN s.status IN ('Finished', 'Lapped') OR s.status LIKE '+%'
                THEN 1 ELSE 0 END)                                    AS finished,
       SUM(CASE WHEN s.status IN ('Accident', 'Collision', 'Collision damage', 'Spun off',
                                  'Damage', 'Puncture', 'Debris')
                THEN 1 ELSE 0 END)                                    AS dnf_incident,
       SUM(CASE WHEN s.status NOT IN ('Finished', 'Lapped', 'Accident', 'Collision',
                                      'Collision damage', 'Spun off', 'Damage', 'Puncture', 'Debris')
                 AND s.status NOT LIKE '+%'
                THEN 1 ELSE 0 END)                                    AS dnf_technical_other,
       ROUND(CAST(100.0 * SUM(CASE WHEN s.status IN ('Finished', 'Lapped') OR s.status LIKE '+%'
                                   THEN 0 ELSE 1 END) / COUNT(*) AS NUMERIC), 1) AS dnf_rate_pct
FROM results r
JOIN races        ra ON ra.race_id        = r.race_id
JOIN constructors c  ON c.constructor_id  = r.constructor_id
JOIN status       s  ON s.status_id       = r.status_id
WHERE ra.year = :year
GROUP BY c.constructor_id, c.name
HAVING COUNT(*) >= :min_starts
ORDER BY dnf_rate_pct ASC, starts DESC
