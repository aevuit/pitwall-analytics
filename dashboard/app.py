"""PitWall Analytics — дашборд Streamlit.

РГР 3:  DATA_SOURCE=db  streamlit run dashboard/app.py
РГР 4:  DATA_SOURCE=api API_URL=http://localhost:8000/api/v1 streamlit run dashboard/app.py
"""
import sys
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent))
import data  # noqa: E402

st.set_page_config(page_title="PitWall Analytics", page_icon="🏁", layout="wide")


@st.cache_data(ttl=600, show_spinner="Завантаження даних…")
def load(name: str, **params) -> pd.DataFrame:
    return data.get(name, **params)


@st.cache_data(ttl=600)
def load_dq(from_year: int):
    return data.data_quality(from_year)


def bar(df, x, y, x_title, y_title, color="#2563eb", order="descending"):
    field = x.split(":")[0]
    return (alt.Chart(df).mark_bar(color=color)
            .encode(x=alt.X(x, title=x_title),
                    y=alt.Y(y, title=y_title, axis=alt.Axis(labelOverlap=False, labelLimit=180),
                            sort=alt.EncodingSortField(field=field, order=order)),
                    tooltip=list(df.columns))
            .properties(height=max(260, 24 * len(df))))


# ---------- бічна панель ----------
st.sidebar.title("🏁 PitWall Analytics")
st.sidebar.caption(f"Джерело даних: **{'REST API' if data.SOURCE == 'api' else 'база даних'}**")
try:
    seasons = load("seasons")
except Exception as exc:
    st.error(f"Не вдалося отримати дані: {exc}")
    st.stop()
year = st.sidebar.selectbox("Сезон", seasons["year"].tolist(), index=0)
st.sidebar.divider()
st.sidebar.caption("Дані: Kaggle «Formula 1 World Championship», погода — Open-Meteo.")

st.title(f"Сезон Формули-1 {year}")
tab_season, tab_teams, tab_drivers, tab_circuits, tab_weather, tab_dq = st.tabs(
    ["Чемпіонат", "Команди", "Пілоти", "Траси", "Погода", "Якість даних"])

# ---------- Чемпіонат (Q1, Q8) ----------
with tab_season:
    standings = load("driver_standings", year=year)
    leader = standings.iloc[0]
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Чемпіон / лідер", leader["driver"])
    pts = leader["championship_points"] if pd.notna(leader["championship_points"]) else leader["race_points"]
    c2.metric("Очки лідера", f"{pts:.0f}")
    c3.metric("Перемог у лідера", int(leader["wins"]))
    c4.metric("Різних переможців", int((standings["wins"] > 0).sum()))

    top = st.slider("Лідерів на графіку", 2, 10, 5)
    prog = load("championship_progress", year=year, top=top)
    st.subheader("Q8. Динаміка чемпіонату")
    st.altair_chart(
        alt.Chart(prog).mark_line(point=True).encode(
            x=alt.X("round:O", title="Етап, №"), y=alt.Y("points:Q", title="Накопичені очки, бали"),
            color=alt.Color("driver:N", title="Пілот"), tooltip=["race", "driver", "points", "position"]),
        use_container_width=True)
    st.subheader("Q1. Підсумкова таблиця пілотів")
    st.dataframe(standings.drop(columns=["driver_id"]), hide_index=True, use_container_width=True)

# ---------- Команди (Q2, Q5) ----------
with tab_teams:
    left, right = st.columns(2)
    with left:
        st.subheader("Q2. Надійність: частка сходів")
        # поле "constructor" конфліктує з Object.prototype.constructor у JS (Vega) — перейменовуємо
        rel = load("constructor_reliability", year=year, min_starts=10).rename(columns={"constructor": "team"})
        parts = {"finished": "Фініш", "dnf_incident": "Схід: аварія",
                 "dnf_technical_other": "Схід: техніка/інше"}
        long = rel.melt(id_vars="team", value_vars=list(parts), var_name="result", value_name="starts_n")
        long["result"] = long["result"].map(parts)
        long["starts_n"] = long["starts_n"].astype(float)
        long["share_pct"] = 100 * long["starts_n"] / long.groupby("team")["starts_n"].transform("sum")
        team_order = rel.sort_values("dnf_rate_pct")["team"].tolist()
        st.altair_chart(alt.Chart(long).mark_bar().encode(
            y=alt.Y("team:N", title="Команда", sort=team_order,
                    axis=alt.Axis(labelOverlap=False, labelLimit=180)),
            x=alt.X("share_pct:Q", title="Частка стартів, %", stack="zero", scale=alt.Scale(domain=[0, 100])),
            color=alt.Color("result:N", title="Результат", sort=list(parts.values()),
                            scale=alt.Scale(domain=list(parts.values()), range=["#2563eb", "#f59e0b", "#dc2626"])),
            order=alt.Order("result:N"),
            tooltip=["team", "result", "starts_n", alt.Tooltip("share_pct:Q", format=".1f")],
        ).properties(height=max(260, 28 * len(rel))), use_container_width=True)
    with right:
        st.subheader("Q5. Середній час піт-стопу")
        pits = load("pit_stops", year=year)
        if pits.empty:
            st.info("Для цього сезону немає даних про піт-стопи (є з 2011 р.).")
        else:
            st.altair_chart(bar(pits.rename(columns={"constructor": "team"}), "avg_pit_s:Q", "team:N",
                                "Середній проїзд піт-лейну, с", "Команда", order="ascending"),
                            use_container_width=True)
            st.caption("Від'ємне diff_vs_field_s — команда швидша за середнє по пелотону.")
            st.dataframe(pits, hide_index=True, use_container_width=True)

# ---------- Пілоти (Q3, Q6, Q10) ----------
with tab_drivers:
    left, right = st.columns(2)
    with left:
        st.subheader("Q3. Відіграні позиції (старт → фініш)")
        gained = load("positions_gained", year=year, min_starts=5)
        st.altair_chart(bar(gained, "avg_positions_gained:Q", "driver:N",
                            "Середньо відіграно позицій, місць", "Пілот"), use_container_width=True)
    with right:
        n_last = st.slider("Останніх етапів для оцінки форми", 3, 10, 5)
        st.subheader(f"Q10. Форма за останні {n_last} етапів")
        form = load("driver_form", year=year, last_races=n_last)
        st.altair_chart(bar(form, "points_last_n:Q", "driver:N",
                            f"Очки за останні {n_last} етапів, бали", "Пілот", color="#16a34a"),
                        use_container_width=True)
    st.subheader("Q6. Дуель з напарником")
    st.dataframe(load("teammate_battle", year=year, min_races=5), hide_index=True, use_container_width=True)

# ---------- Траси (Q4, Q9) ----------
with tab_circuits:
    from_year = st.slider("Враховувати сезони від", 1996, int(year), max(2000, int(year) - 15))
    left, right = st.columns(2)
    with left:
        st.subheader("Q4. Перемога з поулу, %")
        pole = load("pole_conversion", from_year=from_year, min_races=5)
        st.altair_chart(bar(pole.head(20), "pole_win_pct:Q", "circuit:N",
                            "Перемог зі старту з поулу, %", "Траса"), use_container_width=True)
    with right:
        st.subheader("Q9. Найшвидші гоночні кола")
        laps = load("fastest_laps", from_year=from_year)
        if not laps.empty:
            laps["year"] = laps["year"].astype(int).astype(str)
        st.dataframe(laps, hide_index=True, use_container_width=True)

# ---------- Погода (Q7) ----------
with tab_weather:
    wet_mm = st.slider("Поріг «дощової» гонки, мм опадів", 0.5, 10.0, 1.0, 0.5)
    w = load("weather_impact", from_year=2010, wet_mm=wet_mm, min_wet_races=3)
    st.subheader("Q7. Відіграні позиції: дощ проти сухої траси")
    if w.empty:
        st.info("Немає погодних даних (перевірте, чи ETL отримав дані Open-Meteo).")
    else:
        line = alt.Chart(pd.DataFrame({"v": [-6, 6]})).mark_line(color="#9ca3af", strokeDash=[4, 4]) \
            .encode(x="v:Q", y="v:Q")
        pts = alt.Chart(w).mark_circle(size=80).encode(
            x=alt.X("avg_gain_dry:Q", title="Сер. відіграно позицій у суху погоду, місць"),
            y=alt.Y("avg_gain_wet:Q", title="Сер. відіграно позицій у дощ, місць"),
            color=alt.Color("wet_advantage:Q", title="Перевага в дощ", scale=alt.Scale(scheme="redblue")),
            tooltip=list(w.columns))
        st.altair_chart(line + pts, use_container_width=True)
        st.caption("Точки над діагоналлю — пілоти, які в дощ виступають відносно краще.")
        st.dataframe(w.head(15), hide_index=True, use_container_width=True)

# ---------- Якість даних ----------
with tab_dq:
    st.subheader("Перевірки якості даних")
    for chk in load_dq(2010):
        icon = "✅" if chk["violations"] == 0 else "⚠️"
        with st.expander(f"{icon} {chk['description']} — порушень: {chk['violations']}"):
            st.dataframe(pd.DataFrame(chk["sample"]), hide_index=True, use_container_width=True)
