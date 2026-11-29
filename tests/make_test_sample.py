"""Генерує НЕВЕЛИКУ ТЕСТОВУ вибірку у форматі CSV Kaggle (лише для smoke-тестів коду).

Імена трас/пілотів/команд вигадані (Circuit A, Driver 01 …), дані НЕ реальні
і не використовуються у звітах. Навмисно додано 3 помилки для перевірки запитів якості даних.
"""
import random
import sys
from pathlib import Path

import pandas as pd

OUT = Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).parent / "sample")
OUT.mkdir(parents=True, exist_ok=True)
rnd = random.Random(42)
N = "\\N"
POINTS = [25, 18, 15, 12, 10, 8, 6, 4, 2, 1]

circuits = pd.DataFrame([{
    "circuitId": i, "circuitRef": f"circuit_{chr(64+i).lower()}", "name": f"Circuit {chr(64+i)}",
    "location": f"Town {i}", "country": ["Italy", "Spain", "UK", "Japan", "Brazil", "USA", "Austria", "Belgium"][i-1],
    "lat": round(rnd.uniform(-30, 55), 4), "lng": round(rnd.uniform(-100, 140), 4), "alt": rnd.randint(0, 800),
    "url": N} for i in range(1, 9)])
constructors = pd.DataFrame([{
    "constructorId": i, "constructorRef": f"team_{i}", "name": f"Team {chr(64+i)}",
    "nationality": "Test", "url": N} for i in range(1, 6)])
drivers = pd.DataFrame([{
    "driverId": i, "driverRef": f"driver_{i:02d}", "number": i, "code": f"D{i:02d}",
    "forename": "Driver", "surname": f"{i:02d}", "dob": f"199{i % 10}-0{1 + i % 9}-15",
    "nationality": "Test", "url": N} for i in range(1, 11)])
status = pd.DataFrame([[1, "Finished"], [3, "Accident"], [4, "Collision"], [5, "Engine"],
                       [11, "+1 Lap"]], columns=["statusId", "status"])
skill = {i: rnd.uniform(0, 6) for i in range(1, 11)}

races, results, quali, pits, laps, dstand, cstand = [], [], [], [], [], [], []
race_id = result_id = 0
for year in (2022, 2023, 2024):
    totals, wins = {d: 0.0 for d in range(1, 11)}, {d: 0 for d in range(1, 11)}
    ctot, cwins = {c: 0.0 for c in range(1, 6)}, {c: 0 for c in range(1, 6)}
    for rnd_no in range(1, 9):
        race_id += 1
        races.append({"raceId": race_id, "year": year, "round": rnd_no, "circuitId": rnd_no,
                      "name": f"Grand Prix {chr(64+rnd_no)}", "date": f"{year}-0{min(rnd_no, 9)}-1{rnd_no % 9}",
                      "time": "13:00:00", "url": N, **{k: N for k in [
                          "fp1_date", "fp1_time", "fp2_date", "fp2_time", "fp3_date", "fp3_time",
                          "quali_date", "quali_time", "sprint_date", "sprint_time"]}})
        q_order = sorted(range(1, 11), key=lambda d: skill[d] + rnd.gauss(0, 2))
        r_order = sorted(range(1, 11), key=lambda d: skill[d] + rnd.gauss(0, 3))
        dnf = {d for d in range(1, 11) if rnd.random() < 0.1}
        classified = [d for d in r_order if d not in dnf] + [d for d in r_order if d in dnf]
        for pos, d in enumerate(classified, 1):
            result_id += 1
            team = (d + 1) // 2
            fin = d not in dnf
            pts = POINTS[pos - 1] if fin and pos <= 10 else 0
            n_laps = 50 if fin else rnd.randint(5, 45)
            st = (1 if pos <= 7 else 11) if fin else rnd.choice([3, 4, 5])
            grid = q_order.index(d) + 1
            results.append({"resultId": result_id, "raceId": race_id, "driverId": d, "constructorId": team,
                            "number": d, "grid": grid, "position": pos if fin else N, "positionText": pos if fin else "R",
                            "positionOrder": pos, "points": pts, "laps": n_laps,
                            "time": N, "milliseconds": 5_400_000 + pos * 3000 if fin else N,
                            "fastestLap": rnd.randint(1, n_laps), "rank": pos, "fastestLapTime": "1:31.000",
                            "fastestLapSpeed": 210.5, "statusId": st})
            quali.append({"qualifyId": result_id, "raceId": race_id, "driverId": d, "constructorId": team,
                          "number": d, "position": grid, "q1": "1:30.500", "q2": N, "q3": N})
            for s_no in range(1, rnd.choice([2, 3])):
                pits.append({"raceId": race_id, "driverId": d, "stop": s_no, "lap": min(n_laps, 15 * s_no),
                             "time": "14:10:00", "duration": "22.5",
                             "milliseconds": rnd.choice([rnd.randint(19000, 26000)] * 9 + [70000])})
            for lap in range(1, n_laps + 1):
                laps.append({"raceId": race_id, "driverId": d, "lap": lap, "position": pos, "time": "1:31.0",
                             "milliseconds": 90000 + rnd.randint(0, 3000) + int(skill[d] * 100) + rnd_no * 500})
            totals[d] += pts
            wins[d] += int(fin and pos == 1)
            ctot[team] += pts
            cwins[team] += int(fin and pos == 1)
        order = sorted(totals, key=lambda d: -totals[d])
        for d in order:
            dstand.append({"driverStandingsId": len(dstand) + 1, "raceId": race_id, "driverId": d,
                           "points": totals[d], "position": order.index(d) + 1, "positionText": order.index(d) + 1,
                           "wins": wins[d]})
        corder = sorted(ctot, key=lambda c: -ctot[c])
        for c in corder:
            cstand.append({"constructorStandingsId": len(cstand) + 1, "raceId": race_id, "constructorId": c,
                           "points": ctot[c], "position": corder.index(c) + 1, "positionText": corder.index(c) + 1,
                           "wins": cwins[c]})

# --- навмисні помилки для DQ-запитів ---
dup = dict(results[0]); dup["resultId"] = result_id + 1; results.append(dup)           # DQ1 дублікат
pits.append({"raceId": 1, "driverId": results[9]["driverId"], "stop": 9, "lap": 99,      # DQ2 піт після сходу
             "time": "15:00:00", "duration": "23.0", "milliseconds": 23000})
for row in results:
    if row["raceId"] == 3 and row["positionOrder"] == 1:
        row["position"] = 12                                                            # DQ3: очки при P12

frames = {"circuits": circuits, "constructors": constructors, "drivers": drivers, "status": status,
          "races": pd.DataFrame(races), "results": pd.DataFrame(results), "qualifying": pd.DataFrame(quali),
          "pit_stops": pd.DataFrame(pits), "lap_times": pd.DataFrame(laps),
          "driver_standings": pd.DataFrame(dstand), "constructor_standings": pd.DataFrame(cstand),
          "seasons": pd.DataFrame({"year": [2022, 2023, 2024], "url": N})}
for name, df in frames.items():
    df.to_csv(OUT / f"{name}.csv", index=False)
print(f"Тестова вибірка записана в {OUT}")
