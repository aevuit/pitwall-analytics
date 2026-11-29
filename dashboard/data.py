"""Шар доступу до даних дашборду.

DATA_SOURCE=db  -> РГР 3: дашборд виконує SQL-запити напряму до БД.
DATA_SOURCE=api -> РГР 4: дашборд отримує ті самі дані через REST API.
"""
import os
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

SOURCE = os.getenv("DATA_SOURCE", "db")
API_URL = os.getenv("API_URL", "http://localhost:8000/api/v1").rstrip("/")

# назва -> (SQL-файл, шлях API)
REGISTRY = {
    "seasons":                 ("seasons", "/seasons"),
    "driver_standings":        ("q01_driver_standings", "/seasons/{year}/driver-standings"),
    "constructor_reliability": ("q02_constructor_reliability", "/seasons/{year}/constructor-reliability"),
    "positions_gained":        ("q03_positions_gained", "/seasons/{year}/positions-gained"),
    "pole_conversion":         ("q04_pole_conversion", "/circuits/pole-conversion"),
    "pit_stops":               ("q05_pit_stops", "/seasons/{year}/pit-stops"),
    "teammate_battle":         ("q06_teammate_battle", "/seasons/{year}/teammate-battle"),
    "weather_impact":          ("q07_weather_impact", "/weather-impact"),
    "championship_progress":   ("q08_championship_progress", "/seasons/{year}/championship-progress"),
    "fastest_laps":            ("q09_fastest_laps", "/circuits/fastest-laps"),
    "driver_form":             ("q10_driver_form", "/seasons/{year}/driver-form"),
}
DQ_QUERIES = [("dq01_duplicate_results", "Дублікати результатів (гонка, пілот)"),
              ("dq02_pit_after_retirement", "Піт-стоп на колі, якого пілот не проїхав"),
              ("dq03_points_outside_top10", "Очки поза топ-10 (з 2010 р.)"),
              ("dq04_missing_data", "Гонки без результатів або погоди")]

_engine = None


def _db():
    global _engine
    if _engine is None:
        from common.db import get_connection
        _engine = get_connection()
    return _engine


def _api_get(path: str, params: dict):
    import requests
    resp = requests.get(API_URL + path, params=params, timeout=60)
    if resp.status_code != 200:
        raise RuntimeError(f"API {resp.status_code}: {resp.json().get('detail', resp.text)}")
    return resp.json()


def get(name: str, **params) -> pd.DataFrame:
    sql_name, path = REGISTRY[name]
    if SOURCE == "api":
        path_params = {k: v for k, v in params.items() if "{" + k + "}" in path}
        query = {k: v for k, v in params.items() if k not in path_params}
        return pd.DataFrame(_api_get(path.format(**path_params), query)["items"])
    from common.db import run_query
    return run_query(_db(), sql_name, params)


def data_quality(from_year: int) -> list[dict]:
    if SOURCE == "api":
        return _api_get("/data-quality", {"from_year": from_year})
    from datetime import date
    from common.db import run_query
    out = []
    for name, descr in DQ_QUERIES:
        df = run_query(_db(), name, {"from_year": from_year, "today": date.today().isoformat()})
        out.append({"check": name, "description": descr, "violations": len(df),
                    "sample": df.head(20).to_dict(orient="records")})
    return out
