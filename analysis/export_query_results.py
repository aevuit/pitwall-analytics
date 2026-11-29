"""РГР 3: виконує всі SQL-запити і зберігає перші рядки результатів у один файл.

Запуск:  python analysis/export_query_results.py   ->  analysis/query_results.json
"""
import json
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from common.db import get_connection, run_query  # noqa: E402

PARAMS = dict(year=2024, min_starts=10, min_races=5, from_year=2009, wet_mm=1.0,
              min_wet_races=3, top=5, last_races=5, today=date.today().isoformat())
QUERIES = ["q01_driver_standings", "q02_constructor_reliability", "q03_positions_gained",
           "q04_pole_conversion", "q05_pit_stops", "q06_teammate_battle", "q07_weather_impact",
           "q08_championship_progress", "q09_fastest_laps", "q10_driver_form",
           "dq01_duplicate_results", "dq02_pit_after_retirement",
           "dq03_points_outside_top10", "dq04_missing_data"]
SPECIAL = {"q03_positions_gained": {"min_starts": 5}, "q09_fastest_laps": {"from_year": 2015},
           "q07_weather_impact": {"from_year": 2010}, "dq04_missing_data": {"from_year": 2010}}

con = get_connection()
out = {}
for name in QUERIES:
    df = run_query(con, name, {**PARAMS, **SPECIAL.get(name, {})})
    if name == "q08_championship_progress":          # лише останній етап сезону
        df = df[df["round"] == df["round"].max()]
    out[name] = {"rows_total": len(df),
                 "rows": json.loads(df.head(10).to_json(orient="records", force_ascii=False))}
    print(f"{name:<32} {len(df):>5} рядків")

path = Path(__file__).resolve().parent / "query_results.json"
path.write_text(json.dumps(out, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
print("Збережено:", path)
