-- DQ4. Повнота: гонки, що вже відбулися, але не мають результатів або погоди.
-- Параметри: :from_year, :today ('YYYY-MM-DD')
SELECT ra.race_id,
       ra.year,
       ra.name,
       ra.race_date,
       CASE WHEN NOT EXISTS (SELECT 1 FROM results r WHERE r.race_id = ra.race_id)
            THEN 1 ELSE 0 END AS no_results,
       CASE WHEN NOT EXISTS (SELECT 1 FROM race_weather w WHERE w.race_id = ra.race_id)
            THEN 1 ELSE 0 END AS no_weather
FROM races ra
WHERE ra.year >= :from_year
  AND ra.race_date < :today
  AND (NOT EXISTS (SELECT 1 FROM results r WHERE r.race_id = ra.race_id)
       OR NOT EXISTS (SELECT 1 FROM race_weather w WHERE w.race_id = ra.race_id))
ORDER BY ra.race_date
