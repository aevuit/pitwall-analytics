-- Q4. На яких трасах поул найчастіше перетворюється на перемогу.
-- Таблиці: results (підзапит переможців), races, circuits. Параметри: :from_year, :min_races
SELECT ci.name                                                       AS circuit,
       ci.country,
       COUNT(*)                                                      AS races,
       SUM(CASE WHEN w.grid = 1 THEN 1 ELSE 0 END)                   AS wins_from_pole,
       ROUND(CAST(100.0 * SUM(CASE WHEN w.grid = 1 THEN 1 ELSE 0 END) / COUNT(*) AS NUMERIC), 1)
                                                                     AS pole_win_pct,
       ROUND(CAST(AVG(1.0 * w.grid) AS NUMERIC), 2)                  AS avg_winner_grid,
       MAX(w.grid)                                                   AS worst_winner_grid
FROM (SELECT r.race_id, r.grid
        FROM results r
       WHERE r.position = 1) w
JOIN races    ra ON ra.race_id    = w.race_id
JOIN circuits ci ON ci.circuit_id = ra.circuit_id
WHERE ra.year >= :from_year
GROUP BY ci.circuit_id, ci.name, ci.country
HAVING COUNT(*) >= :min_races
ORDER BY pole_win_pct DESC, races DESC
