# PitWall Analytics

Інформаційна система аналітики Формули-1 (предметна область **Sports**).
РГР 1–4 з дисципліни «Проєктування інформаційних систем».

| Компонент | Технологія | Каталог |
|---|---|---|
| База даних | PostgreSQL 16 | `db/schema.sql` |
| ETL (завантаження даних) | Python, pandas, SQLAlchemy | `etl/load.py` |
| Аналітичні SQL-запити (РГР 3) | SQL | `sql/queries/` |
| REST API (РГР 4) | FastAPI | `api/main.py`, `docs/openapi.yaml` |
| Дашборд | Streamlit + Altair | `dashboard/` |
| Візуалізація даних (РГР 2) | matplotlib | `analysis/visualize.py` |

## Джерела даних

1. **Kaggle: Formula 1 World Championship (1950–2024)**: https://www.kaggle.com/datasets/rohanrao/formula-1-world-championship-1950-2020
2. **Open-Meteo Historical Weather API**: https://open-meteo.com/en/docs/historical-weather-api (ETL отримує дані автоматично, ключ API не потрібен)

## Швидкий старт (РГР 4)

1. Завантажте архів з Kaggle (кнопка **Download**) і розпакуйте всі `*.csv` у `data/raw/`.
2. Запустіть систему:
   ```bash
   docker compose up --build
   ```
   Перший запуск: ETL завантажить CSV і погоду в PostgreSQL. Це займає кілька хвилин.
3. Відкрийте:
   - дашборд: http://localhost:8080
   - документацію API (Swagger): http://localhost:8000/docs

Повторне завантаження даних: `docker compose down -v && docker compose up --build`.

## Запуск без Docker (РГР 2–3)

```bash
pip install -r etl/requirements.txt -r dashboard/requirements.txt -r analysis/requirements.txt
python -m etl.load                         # створює SQLite-базу pitwall.db
python analysis/visualize.py               # РГР 2: графіки в analysis/charts/
DATA_SOURCE=db streamlit run dashboard/app.py   # РГР 3: дашборд напряму з БД
```
У Windows PowerShell змінну задають так: `$env:DATA_SOURCE="db"; streamlit run dashboard/app.py`.

## Тести

```bash
python tests/test_queries.py
```
Скрипт генерує невелику **тестову** вибірку з вигаданими назвами, завантажує її в SQLite і виконує всі SQL-запити.
