"""Smoke-тест: ETL на тестовій вибірці (SQLite) + виконання всіх SQL-запитів."""
import os
import random
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB = ROOT / "tests" / "test.db"
SAMPLE = ROOT / "tests" / "sample"
os.environ.update(DATABASE_URL=f"sqlite:///{DB}", RAW_DIR=str(SAMPLE), SKIP_WEATHER="1")
sys.path.insert(0, str(ROOT))

subprocess.run([sys.executable, str(ROOT / "tests" / "make_test_sample.py"), str(SAMPLE)], check=True)
if DB.exists():
    DB.unlink()
from etl import load  # noqa: E402
load.main()

import pandas as pd  # noqa: E402
from common.db import get_connection, run_query, write_df  # noqa: E402
con = get_connection()
races = pd.read_sql("SELECT race_id FROM races", con)
rnd = random.Random(1)
write_df(con, pd.DataFrame({"race_id": races.race_id, "temp_max_c": 25.0, "temp_min_c": 15.0,
                            "precipitation_mm": [rnd.choice([0, 0, 0, 5.2]) for _ in races.race_id],
                            "wind_max_kmh": 12.0, "source": "test"}).iloc[:-1], "race_weather")

P = dict(year=2024, min_starts=4, min_races=3, from_year=2022, wet_mm=1.0, min_wet_races=1,
         top=5, last_races=3, today="2026-11-29")
names = sorted(p.stem for p in (ROOT / "sql" / "queries").glob("*.sql"))
ok = True
for name in names:
    try:
        df = run_query(con, name, P)
        print(f"OK  {name:<30} {len(df):>4} рядків  {list(df.columns)[:6]}")
    except Exception as exc:
        ok = False
        print(f"ERR {name}: {exc}")
sys.exit(0 if ok else 1)
