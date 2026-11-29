"""PitWall Analytics REST API (FastAPI).

Кожен ендпоінт виконує один SQL-запит з РГР 3 (каталог sql/queries) і повертає JSON
у форматі {"params": {...}, "count": N, "items": [...]}.
Запуск локально:  uvicorn api.main:app --reload     Документація: /docs, /openapi.json
"""
import sys
from datetime import date
from pathlib import Path
from typing import Generic, Optional, TypeVar

import pandas as pd
from fastapi import FastAPI, HTTPException, Path as PathParam, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from common.db import get_connection, run_query  # noqa: E402

app = FastAPI(
    title="PitWall Analytics API",
    version="1.0.0",
    description="Аналітика Формули-1: результати, команди, піт-стопи, траси та погода.",
)
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["GET"], allow_headers=["*"])
engine = get_connection()
T = TypeVar("T")


# ---------- схеми відповідей ----------
class ErrorResponse(BaseModel):
    detail: str = Field(..., examples=["Сезон 1949 відсутній у базі даних"])


class Page(BaseModel, Generic[T]):
    params: dict
    count: int
    items: list[T]


class Season(BaseModel):
    year: int
    races: int


class DriverStanding(BaseModel):
    driver_id: int
    driver: str
    nationality: Optional[str]
    constructor: Optional[str]
    starts: int
    race_points: float
    wins: int
    podiums: int
    dnf: int
    championship_points: Optional[float]
    championship_position: Optional[int]


class ConstructorReliability(BaseModel):
    constructor: str
    starts: int
    finished: int
    dnf_incident: int
    dnf_technical_other: int
    dnf_rate_pct: float


class PositionsGained(BaseModel):
    driver: str
    constructor: str
    classified_starts: int
    avg_grid: float
    avg_finish: float
    avg_positions_gained: float
    best_gain: int


class PoleConversion(BaseModel):
    circuit: str
    country: Optional[str]
    races: int
    wins_from_pole: int
    pole_win_pct: float
    avg_winner_grid: float
    worst_winner_grid: int


class PitStopStats(BaseModel):
    constructor: str
    pit_stops: int
    avg_pit_s: float
    best_pit_s: float
    diff_vs_field_s: float


class TeammateBattle(BaseModel):
    driver: str
    constructor: str
    head_to_head_races: int
    ahead_of_teammate: int
    ahead_pct: float
    points: float
    teammate_points: float


class WeatherImpact(BaseModel):
    driver: str
    wet_races: int
    dry_races: int
    avg_gain_wet: Optional[float]
    avg_gain_dry: Optional[float]
    wet_advantage: Optional[float]


class ChampionshipPoint(BaseModel):
    round: int
    race: str
    code: Optional[str]
    driver: str
    points: float
    position: Optional[int]
    wins: int


class FastestLap(BaseModel):
    circuit: str
    country: Optional[str]
    races: int
    year: int
    driver: str
    best_lap_s: float
    avg_lap_s: float


class DriverForm(BaseModel):
    driver: str
    constructor: str
    races: int
    points_last_n: float
    avg_points_last_n: float
    avg_finish_last_n: float
    avg_points_season: Optional[float]


class QualityCheck(BaseModel):
    check: str
    description: str
    violations: int
    sample: list[dict]


ERRORS_SEASON = {404: {"model": ErrorResponse, "description": "Сезон не знайдено"},
                 503: {"model": ErrorResponse, "description": "База даних недоступна"}}
ERRORS = {503: {"model": ErrorResponse, "description": "База даних недоступна"}}


# ---------- допоміжні функції ----------
def query(name: str, **params) -> list[dict]:
    try:
        df = run_query(engine, name, params)
    except Exception as exc:  # з'єднання, відсутні таблиці тощо
        raise HTTPException(status_code=503, detail=f"Помилка бази даних: {exc.__class__.__name__}")
    df = df.astype(object).where(pd.notna(df), None)
    return df.to_dict(orient="records")


def page(name: str, **params) -> dict:
    items = query(name, **params)
    return {"params": params, "count": len(items), "items": items}


def ensure_season(year: int) -> None:
    if year not in {s["year"] for s in query("seasons")}:
        raise HTTPException(status_code=404, detail=f"Сезон {year} відсутній у базі даних")


YEAR = PathParam(..., ge=1950, le=2100, description="Сезон (рік)", examples=[2023])


# ---------- ендпоінти ----------
@app.get("/health", tags=["service"], summary="Перевірка стану сервісу та БД", responses=ERRORS)
def health():
    query("seasons")
    return {"status": "ok"}


@app.get("/api/v1/seasons", response_model=Page[Season], tags=["seasons"],
         summary="Список сезонів, для яких є результати", responses=ERRORS)
def seasons():
    return page("seasons")


@app.get("/api/v1/seasons/{year}/driver-standings", response_model=Page[DriverStanding],
         tags=["seasons"], summary="Q1. Підсумки сезону по пілотах", responses=ERRORS_SEASON)
def driver_standings(year: int = YEAR):
    ensure_season(year)
    return page("q01_driver_standings", year=year)


@app.get("/api/v1/seasons/{year}/constructor-reliability", response_model=Page[ConstructorReliability],
         tags=["constructors"], summary="Q2. Надійність команд (частка сходів)", responses=ERRORS_SEASON)
def constructor_reliability(year: int = YEAR,
                            min_starts: int = Query(10, ge=1, le=100, description="Мін. кількість стартів")):
    ensure_season(year)
    return page("q02_constructor_reliability", year=year, min_starts=min_starts)


@app.get("/api/v1/seasons/{year}/positions-gained", response_model=Page[PositionsGained],
         tags=["drivers"], summary="Q3. Відіграні позиції від старту до фінішу", responses=ERRORS_SEASON)
def positions_gained(year: int = YEAR,
                     min_starts: int = Query(5, ge=1, le=30, description="Мін. кількість класифікованих стартів")):
    ensure_season(year)
    return page("q03_positions_gained", year=year, min_starts=min_starts)


@app.get("/api/v1/circuits/pole-conversion", response_model=Page[PoleConversion],
         tags=["circuits"], summary="Q4. Конверсія поулу в перемогу по трасах", responses=ERRORS)
def pole_conversion(from_year: int = Query(2000, ge=1950, le=2100, description="Початковий сезон"),
                    min_races: int = Query(5, ge=1, le=80, description="Мін. кількість гонок на трасі")):
    return page("q04_pole_conversion", from_year=from_year, min_races=min_races)


@app.get("/api/v1/seasons/{year}/pit-stops", response_model=Page[PitStopStats],
         tags=["constructors"], summary="Q5. Швидкість піт-стопів команд", responses=ERRORS_SEASON)
def pit_stops(year: int = YEAR):
    ensure_season(year)
    return page("q05_pit_stops", year=year)


@app.get("/api/v1/seasons/{year}/teammate-battle", response_model=Page[TeammateBattle],
         tags=["drivers"], summary="Q6. Дуель з напарником по команді", responses=ERRORS_SEASON)
def teammate_battle(year: int = YEAR,
                    min_races: int = Query(5, ge=1, le=30, description="Мін. кількість спільних гонок")):
    ensure_season(year)
    return page("q06_teammate_battle", year=year, min_races=min_races)


@app.get("/api/v1/weather-impact", response_model=Page[WeatherImpact],
         tags=["weather"], summary="Q7. Вплив дощу на результати пілотів", responses=ERRORS)
def weather_impact(from_year: int = Query(2010, ge=1950, le=2100, description="Початковий сезон"),
                   wet_mm: float = Query(1.0, ge=0.1, le=100, description="Поріг опадів «дощової» гонки, мм"),
                   min_wet_races: int = Query(3, ge=1, le=50, description="Мін. кількість дощових гонок")):
    return page("q07_weather_impact", from_year=from_year, wet_mm=wet_mm, min_wet_races=min_wet_races)


@app.get("/api/v1/seasons/{year}/championship-progress", response_model=Page[ChampionshipPoint],
         tags=["seasons"], summary="Q8. Динаміка чемпіонату по етапах", responses=ERRORS_SEASON)
def championship_progress(year: int = YEAR,
                          top: int = Query(5, ge=1, le=20, description="Скільки лідерів показати")):
    ensure_season(year)
    return page("q08_championship_progress", year=year, top=top)


@app.get("/api/v1/circuits/fastest-laps", response_model=Page[FastestLap],
         tags=["circuits"], summary="Q9. Найшвидші гоночні кола на трасах", responses=ERRORS)
def fastest_laps(from_year: int = Query(2015, ge=1996, le=2100, description="Початковий сезон")):
    return page("q09_fastest_laps", from_year=from_year)


@app.get("/api/v1/seasons/{year}/driver-form", response_model=Page[DriverForm],
         tags=["drivers"], summary="Q10. Форма пілотів за останні N етапів", responses=ERRORS_SEASON)
def driver_form(year: int = YEAR,
                last_races: int = Query(5, ge=1, le=24, description="Кількість останніх етапів")):
    ensure_season(year)
    return page("q10_driver_form", year=year, last_races=last_races)


DQ = [("dq01_duplicate_results", "Дублікати результатів (гонка, пілот)"),
      ("dq02_pit_after_retirement", "Піт-стоп на колі, якого пілот не проїхав"),
      ("dq03_points_outside_top10", "Очки поза топ-10 (з 2010 р.)"),
      ("dq04_missing_data", "Гонки без результатів або погоди")]


@app.get("/api/v1/data-quality", response_model=list[QualityCheck], tags=["service"],
         summary="Перевірки якості даних", responses=ERRORS)
def data_quality(from_year: int = Query(2010, ge=1950, le=2100, description="Початковий сезон для DQ4")):
    out = []
    for name, descr in DQ:
        rows = query(name, from_year=from_year, today=date.today().isoformat())
        out.append({"check": name, "description": descr, "violations": len(rows), "sample": rows[:20]})
    return out
