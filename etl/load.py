"""ETL PitWall Analytics: завантаження даних з джерел у БД.

Джерело 1: Kaggle «Formula 1 World Championship (1950-2024)» — CSV-файли в data/raw/
           https://www.kaggle.com/datasets/rohanrao/formula-1-world-championship-1950-2020
Джерело 2: Open-Meteo Historical Weather API — погода на трасі в день гонки
           https://open-meteo.com/en/docs/historical-weather-api

Запуск:  python -m etl.load            (змінні середовища: DATABASE_URL, RAW_DIR,
                                         FROM_YEAR, WEATHER_FROM_YEAR, SKIP_WEATHER, SKIP_IF_LOADED)
"""
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import date, timedelta
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from common.db import ROOT, execute_script, get_connection, read_sql, write_df  # noqa: E402

RAW_DIR = Path(os.getenv("RAW_DIR", ROOT / "data" / "raw"))
SCHEMA = ROOT / "db" / "schema.sql"
FROM_YEAR = int(os.getenv("FROM_YEAR", "1950"))
WEATHER_FROM_YEAR = int(os.getenv("WEATHER_FROM_YEAR", "2010"))
OPEN_METEO_URL = "https://archive-api.open-meteo.com/v1/archive"

# Відповідність: файл Kaggle -> (таблиця БД, {колонка CSV: колонка БД})
TABLES = {
    "circuits.csv": ("circuits", {
        "circuitId": "circuit_id", "circuitRef": "circuit_ref", "name": "name",
        "location": "location", "country": "country", "lat": "lat", "lng": "lng", "alt": "alt"}),
    "drivers.csv": ("drivers", {
        "driverId": "driver_id", "driverRef": "driver_ref", "number": "number", "code": "code",
        "forename": "forename", "surname": "surname", "dob": "dob", "nationality": "nationality"}),
    "constructors.csv": ("constructors", {
        "constructorId": "constructor_id", "constructorRef": "constructor_ref",
        "name": "name", "nationality": "nationality"}),
    "status.csv": ("status", {"statusId": "status_id", "status": "status"}),
    "races.csv": ("races", {
        "raceId": "race_id", "year": "year", "round": "round", "circuitId": "circuit_id",
        "name": "name", "date": "race_date", "time": "race_time"}),
    "results.csv": ("results", {
        "resultId": "result_id", "raceId": "race_id", "driverId": "driver_id",
        "constructorId": "constructor_id", "number": "car_number", "grid": "grid",
        "position": "position", "positionOrder": "position_order", "points": "points",
        "laps": "laps", "milliseconds": "milliseconds", "fastestLap": "fastest_lap",
        "rank": "fastest_lap_rank", "fastestLapTime": "fastest_lap_time",
        "fastestLapSpeed": "fastest_lap_speed", "statusId": "status_id"}),
    "qualifying.csv": ("qualifying", {
        "qualifyId": "qualify_id", "raceId": "race_id", "driverId": "driver_id",
        "constructorId": "constructor_id", "position": "position", "q1": "q1", "q2": "q2", "q3": "q3"}),
    "pit_stops.csv": ("pit_stops", {
        "raceId": "race_id", "driverId": "driver_id", "stop": "stop", "lap": "lap",
        "time": "local_time", "milliseconds": "milliseconds"}),
    "lap_times.csv": ("lap_times", {
        "raceId": "race_id", "driverId": "driver_id", "lap": "lap",
        "position": "position", "milliseconds": "milliseconds"}),
    "driver_standings.csv": ("driver_standings", {
        "driverStandingsId": "driver_standings_id", "raceId": "race_id", "driverId": "driver_id",
        "points": "points", "position": "position", "wins": "wins"}),
    "constructor_standings.csv": ("constructor_standings", {
        "constructorStandingsId": "constructor_standings_id", "raceId": "race_id",
        "constructorId": "constructor_id", "points": "points", "position": "position", "wins": "wins"}),
}
INT_COLS = {"number", "car_number", "grid", "position", "laps", "milliseconds", "fastest_lap",
            "fastest_lap_rank", "alt"}


def read_source(file_name: str) -> pd.DataFrame:
    table, mapping = TABLES[file_name]
    path = RAW_DIR / file_name
    if not path.exists():
        raise FileNotFoundError(
            f"Немає {path}. Завантажте архів з Kaggle і розпакуйте CSV у {RAW_DIR}")
    df = pd.read_csv(path, na_values=["\\N", ""], keep_default_na=False, encoding="utf-8")
    df = df[list(mapping)].rename(columns=mapping)
    for col in INT_COLS & set(df.columns):
        df[col] = pd.to_numeric(df[col], errors="coerce").astype("Int64")
    return df


def extract_f1() -> dict[str, pd.DataFrame]:
    data = {TABLES[f][0]: read_source(f) for f in TABLES}
    races = data["races"]
    races = races[races["year"] >= FROM_YEAR]
    data["races"] = races
    keep = set(races["race_id"])
    for t in ("results", "qualifying", "pit_stops", "lap_times",
              "driver_standings", "constructor_standings"):
        data[t] = data[t][data[t]["race_id"].isin(keep)]
    return data


def _get_json(url: str, tries: int = 6) -> dict:
    """GET з повторами: на 429 (ліміт Open-Meteo) чекаємо й пробуємо знову."""
    for attempt in range(tries):
        try:
            with urllib.request.urlopen(url, timeout=60) as resp:
                return json.load(resp)
        except urllib.error.HTTPError as exc:
            if exc.code != 429 or attempt == tries - 1:
                raise
            wait = 65
            print(f"  … ліміт Open-Meteo (429), чекаю {wait} с")
            time.sleep(wait)


def fetch_weather(races: pd.DataFrame, circuits: pd.DataFrame, skip_ids=frozenset()) -> pd.DataFrame:
    """Один запит на гонку (один день): мінімальна «вага» запиту для лімітів Open-Meteo."""
    latest = (date.today() - timedelta(days=7)).isoformat()
    df = races[(races["year"] >= WEATHER_FROM_YEAR) & (races["race_date"] <= latest)
               & (~races["race_id"].isin(skip_ids))]
    df = df.merge(circuits[["circuit_id", "lat", "lng"]], on="circuit_id").sort_values("race_date")
    rows = []
    for n, race in enumerate(df.itertuples(), 1):
        query = urllib.parse.urlencode({
            "latitude": race.lat, "longitude": race.lng,
            "start_date": race.race_date, "end_date": race.race_date,
            "daily": "temperature_2m_max,temperature_2m_min,precipitation_sum,wind_speed_10m_max",
            "timezone": "auto"})
        try:
            daily = _get_json(f"{OPEN_METEO_URL}?{query}")["daily"]
        except Exception as exc:  # мережа — пропускаємо гонку, ETL не падає
            print(f"  ! погода для гонки {race.race_id} не отримана: {exc}")
            continue
        rows.append({
            "race_id": int(race.race_id),
            "temp_max_c": daily["temperature_2m_max"][0],
            "temp_min_c": daily["temperature_2m_min"][0],
            "precipitation_mm": daily["precipitation_sum"][0],
            "wind_max_kmh": daily["wind_speed_10m_max"][0],
            "source": "open-meteo"})
        if n % 50 == 0:
            print(f"  погода: {n}/{len(df)}")
        time.sleep(0.25)  # ввічливо щодо ліміту безкоштовного API
    return pd.DataFrame(rows)


def fill_missing_weather(con) -> None:
    """Довантажує погоду для гонок, яких ще немає в race_weather."""
    races = read_sql(con, "SELECT race_id, year, circuit_id, race_date FROM races")
    races["race_date"] = races["race_date"].astype(str)
    circuits = read_sql(con, "SELECT circuit_id, lat, lng FROM circuits")
    have = set(read_sql(con, "SELECT race_id FROM race_weather")["race_id"])
    weather = fetch_weather(races, circuits, skip_ids=have)
    write_df(con, weather, "race_weather")
    print(f"  race_weather: додано {len(weather)} рядків (було {len(have)})")


def already_loaded(con) -> bool:
    try:
        return int(read_sql(con, "SELECT COUNT(*) AS n FROM results").iloc[0, 0]) > 0
    except Exception:
        return False


def main() -> None:
    con = get_connection()
    if os.getenv("SKIP_IF_LOADED", "0") == "1" and already_loaded(con):
        print("Дані вже завантажені — пропускаю імпорт CSV.")
        if os.getenv("SKIP_WEATHER", "0") != "1":
            print("Перевіряю, чи вся погода завантажена…")
            fill_missing_weather(con)
        print("Готово.")
        return
    print("1/3 Створення схеми БД")
    execute_script(con, SCHEMA.read_text(encoding="utf-8"))

    print(f"2/3 Завантаження CSV Kaggle з {RAW_DIR} (сезони від {FROM_YEAR})")
    data = extract_f1()
    order = ["circuits", "drivers", "constructors", "status", "races", "results", "qualifying",
             "pit_stops", "lap_times", "driver_standings", "constructor_standings"]
    for table in order:
        write_df(con, data[table], table)
        print(f"  {table:<24} {len(data[table]):>8} рядків")

    if os.getenv("SKIP_WEATHER", "0") == "1":
        print("3/3 Погоду пропущено (SKIP_WEATHER=1)")
    else:
        print(f"3/3 Погода Open-Meteo для гонок від {WEATHER_FROM_YEAR}")
        weather = fetch_weather(data["races"], data["circuits"])
        write_df(con, weather, "race_weather")
        print(f"  race_weather             {len(weather):>8} рядків")
    print("Готово.")


if __name__ == "__main__":
    main()
