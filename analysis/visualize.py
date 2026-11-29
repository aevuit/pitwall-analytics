"""РГР 2: візуалізація реальних даних з БД PitWall Analytics.

Запуск:  python analysis/visualize.py      ->  PNG у analysis/charts/
"""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from common.db import get_connection, read_sql  # noqa: E402

OUT = Path(__file__).resolve().parent / "charts"
OUT.mkdir(exist_ok=True)
plt.rcParams.update({"font.family": "DejaVu Sans", "figure.dpi": 130, "axes.grid": True,
                     "grid.alpha": .3, "axes.spines.top": False, "axes.spines.right": False})
BLUE, RED, GREY = "#2563eb", "#dc2626", "#6b7280"
con = get_connection()


def save(fig, name):
    fig.tight_layout()
    fig.savefig(OUT / name)
    plt.close(fig)
    print("  збережено", OUT / name)


# 1. Неперервна числова величина -> гістограма
pit = read_sql(con, "SELECT milliseconds / 1000.0 AS s FROM pit_stops WHERE milliseconds < 60000")
fig, ax = plt.subplots(figsize=(8, 4.5))
ax.hist(pit["s"], bins=60, color=BLUE)
ax.axvline(pit["s"].median(), color=RED, ls="--", label=f"медіана {pit['s'].median():.1f} с")
ax.set(title="Розподіл тривалості піт-стопів (проїзд піт-лейну)",
       xlabel="Тривалість, с", ylabel="Кількість піт-стопів, шт.")
ax.legend()
save(fig, "01_pit_stop_duration_hist.png")

# 2. Категоріальна величина -> горизонтальна стовпчикова діаграма
nat = read_sql(con, """SELECT nationality, COUNT(*) AS n FROM drivers
                       GROUP BY nationality ORDER BY n DESC LIMIT 15""")
fig, ax = plt.subplots(figsize=(8, 5))
ax.barh(nat["nationality"][::-1], nat["n"][::-1], color=BLUE)
ax.set(title="Топ-15 національностей пілотів Ф-1 (1950 – сьогодні)",
       xlabel="Кількість пілотів, осіб", ylabel="Національність")
save(fig, "02_driver_nationality_bar.png")

# 3. Часовий ряд -> лінійний графік
per_year = read_sql(con, """SELECT ra.year, COUNT(DISTINCT ra.race_id) AS races,
                                   COUNT(DISTINCT r.driver_id) AS drivers
                            FROM races ra JOIN results r ON r.race_id = ra.race_id
                            GROUP BY ra.year ORDER BY ra.year""")
fig, ax = plt.subplots(figsize=(9, 4.5))
ax.plot(per_year["year"], per_year["races"], color=BLUE, marker="o", ms=3, label="Гонок у сезоні")
ax2 = ax.twinx()
ax2.plot(per_year["year"], per_year["drivers"], color=GREY, ls="--", label="Пілотів, що стартували")
ax.set(title="Кількість гонок і пілотів за сезонами",
       xlabel="Сезон, рік", ylabel="Гонок, шт.")
ax2.set_ylabel("Пілотів, осіб")
ax.legend(loc="upper left"); ax2.legend(loc="lower right")
save(fig, "03_races_per_season_line.png")

# 4. Географічні координати -> точкова карта
geo = read_sql(con, """SELECT ci.name, ci.lat, ci.lng, COUNT(ra.race_id) AS races
                       FROM circuits ci JOIN races ra ON ra.circuit_id = ci.circuit_id
                       GROUP BY ci.circuit_id, ci.name, ci.lat, ci.lng""")
fig, ax = plt.subplots(figsize=(10, 5))
sc = ax.scatter(geo["lng"], geo["lat"], s=geo["races"] * 4 + 10, c=geo["races"], cmap="Blues",
                edgecolor="k", linewidth=.4)
for _, row in geo.nlargest(8, "races").iterrows():
    ax.annotate(row["name"], (row["lng"], row["lat"]), fontsize=7, xytext=(4, 4), textcoords="offset points")
fig.colorbar(sc, ax=ax, label="Проведено гонок, шт.")
ax.set(title="Траси Ф-1 на карті світу (розмір точки = кількість гонок)",
       xlabel="Довгота, °", ylabel="Широта, °", xlim=(-180, 180), ylim=(-60, 70))
save(fig, "04_circuits_map_scatter.png")

# 5. Зв'язок двох числових величин -> box plot
gf = read_sql(con, """SELECT r.grid, r.position FROM results r JOIN races ra ON ra.race_id = r.race_id
                      WHERE ra.year >= 2010 AND r.grid BETWEEN 1 AND 20 AND r.position IS NOT NULL""")
fig, ax = plt.subplots(figsize=(10, 5))
groups = [gf.loc[gf["grid"] == g, "position"] for g in range(1, 21)]
ax.boxplot(groups, tick_labels=range(1, 21), showfliers=False, patch_artist=True,
           boxprops=dict(facecolor="#bfdbfe"), medianprops=dict(color=RED))
ax.plot(range(1, 21), range(1, 21), color=GREY, ls=":", label="фініш = старт")
ax.set(title="Фінішна позиція залежно від стартової (сезони 2010+, лише фінішери)",
       xlabel="Стартова позиція, місце", ylabel="Фінішна позиція, місце")
ax.invert_yaxis(); ax.legend()
save(fig, "05_grid_vs_finish_box.png")

# 6. Погодні дані (джерело 2) -> гістограма + частка дощових гонок
w = read_sql(con, "SELECT temp_max_c, precipitation_mm FROM race_weather")
if not w.empty:
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(10, 4.2))
    a1.hist(w["temp_max_c"].dropna(), bins=25, color=BLUE)
    a1.set(title="Макс. температура повітря в день гонки", xlabel="Температура, °C", ylabel="Гонок, шт.")
    cats = pd.cut(w["precipitation_mm"], [-0.01, 0.0, 1, 5, 1000],
                  labels=["0 мм", "0–1 мм", "1–5 мм", "> 5 мм"]).value_counts().sort_index()
    a2.bar(cats.index.astype(str), cats.values, color=[GREY, "#93c5fd", BLUE, "#1e3a8a"])
    a2.set(title="Опади в день гонки", xlabel="Опади за добу, мм", ylabel="Гонок, шт.")
    fig.suptitle("Погодні умови на гонках (Open-Meteo)")
    save(fig, "06_race_weather.png")

# Короткі числа для висновків у звіті
print("\nДля висновків:")
print(f"  піт-стопів: {len(pit)}, медіана {pit['s'].median():.2f} с, 90-й перцентиль {pit['s'].quantile(.9):.2f} с")
print(f"  найбільше пілотів: {nat.iloc[0]['nationality']} ({nat.iloc[0]['n']})")
print(f"  гонок у сезоні: мін {per_year['races'].min()}, макс {per_year['races'].max()} "
      f"({int(per_year.loc[per_year['races'].idxmax(), 'year'])})")
print(f"  траса з найбільшою кількістю гонок: {geo.loc[geo['races'].idxmax(), 'name']}")
print(f"  кореляція старт/фініш (2010+): {gf['grid'].corr(gf['position']):.2f}")
if not w.empty:
    print(f"  дощових гонок (>=1 мм): {(w['precipitation_mm'] >= 1).mean() * 100:.0f}%")
