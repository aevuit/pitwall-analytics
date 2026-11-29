"""Спільний шар доступу до БД для ETL, API та дашборду.

Працює з SQLAlchemy (PostgreSQL у Docker) або, якщо SQLAlchemy не встановлено,
напряму з sqlite3 (локальна перевірка без Docker).
"""
import os
import re
import sqlite3
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
SQL_DIR = Path(os.getenv("SQL_DIR", ROOT / "sql" / "queries"))
DEFAULT_URL = "sqlite:///" + str(ROOT / "pitwall.db")
_PARAM_RE = re.compile(r"(?<!:):([a-zA-Z_]\w*)")


def get_connection(url: str | None = None):
    """Повертає SQLAlchemy Engine або sqlite3.Connection."""
    url = url or os.getenv("DATABASE_URL", DEFAULT_URL)
    try:
        from sqlalchemy import create_engine
        return create_engine(url, pool_pre_ping=True)
    except ImportError:
        if not url.startswith("sqlite:///"):
            raise RuntimeError("Для PostgreSQL потрібен пакет sqlalchemy + psycopg2")
        return sqlite3.connect(url.replace("sqlite:///", "", 1))


def _is_sqlalchemy(con) -> bool:
    return not isinstance(con, sqlite3.Connection)


def execute_script(con, sql: str) -> None:
    """Виконує кілька SQL-інструкцій, розділених ';'."""
    statements = [s for s in (st.strip() for st in sql.split(";")) if _has_code(s)]
    if _is_sqlalchemy(con):
        from sqlalchemy import text
        with con.begin() as c:
            for st in statements:
                c.execute(text(st))
    else:
        for st in statements:
            con.execute(st)
        con.commit()


def _has_code(stmt: str) -> bool:
    return any(line.strip() and not line.strip().startswith("--") for line in stmt.splitlines())


def write_df(con, df: pd.DataFrame, table: str) -> None:
    if df.empty:
        return
    if _is_sqlalchemy(con):
        with con.begin() as c:
            df.to_sql(table, c, if_exists="append", index=False, method="multi", chunksize=2000)
    else:
        df.to_sql(table, con, if_exists="append", index=False, chunksize=2000)
        con.commit()


def load_query(name: str) -> str:
    return (SQL_DIR / f"{name}.sql").read_text(encoding="utf-8")


def read_sql(con, sql: str, params: dict | None = None) -> pd.DataFrame:
    used = set(_PARAM_RE.findall(sql))
    params = {k: v for k, v in (params or {}).items() if k in used}
    missing = used - params.keys()
    if missing:
        raise ValueError(f"Не передано параметри: {sorted(missing)}")
    if _is_sqlalchemy(con):
        from sqlalchemy import text
        with con.connect() as c:
            return pd.read_sql(text(sql), c, params=params)
    return pd.read_sql(sql, con, params=params)


def run_query(con, name: str, params: dict | None = None) -> pd.DataFrame:
    """Виконує іменований запит з каталогу sql/queries."""
    return read_sql(con, load_query(name), params)
