-- Допоміжний: сезони, для яких є результати
SELECT ra.year, COUNT(DISTINCT ra.race_id) AS races
FROM races ra
JOIN results r ON r.race_id = ra.race_id
GROUP BY ra.year
ORDER BY ra.year DESC
