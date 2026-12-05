import re
import sqlite3

import pandas as pd

from config.settings import SQL_ROW_LIMIT

_ALLOWED_ACTIONS = {sqlite3.SQLITE_SELECT, sqlite3.SQLITE_READ, sqlite3.SQLITE_FUNCTION,
                    sqlite3.SQLITE_RECURSIVE}


def _authorizer(action, arg1, arg2, dbname, source):
    # Only reads are allowed; everything else (writes, DDL, PRAGMA, ATTACH...) is denied by SQLite itself.
    return sqlite3.SQLITE_OK if action in _ALLOWED_ACTIONS else sqlite3.SQLITE_DENY


def strip_sql(query):
    """Remove comments, whitespace and trailing semicolons."""
    q = re.sub(r"/\*.*?\*/", " ", query, flags=re.S)
    q = re.sub(r"--[^\n]*", " ", q)
    return q.strip().rstrip(";").strip()


def extract_sql(text):
    """Pull a SQL statement out of an AI reply (handles ```sql fences)."""
    m = re.search(r"```(?:sql)?\s*(.*?)```", text, re.S | re.I)
    return (m.group(1) if m else text).strip()


def dataframe_to_sqlite(df, table="dataset"):
    conn = sqlite3.connect(":memory:")
    data = df.copy()
    data.columns = [str(c) for c in data.columns]
    data.to_sql(table, conn, index=False, if_exists="replace")
    return conn


def run_safe_sql(df, query):
    q = strip_sql(query)
    if not q:
        raise ValueError("Enter a SQL query first.")
    if not re.match(r"(select|with)\b", q, re.I):
        raise ValueError("Only SELECT queries are allowed.")
    if ";" in q:
        raise ValueError("Only one read-only SELECT statement is allowed.")
    conn = dataframe_to_sqlite(df)
    conn.set_authorizer(_authorizer)
    try:
        # Wrapping guarantees the row cap even when the user wrote their own LIMIT.
        return pd.read_sql_query(f"SELECT * FROM ({q}) LIMIT {SQL_ROW_LIMIT}", conn)
    except sqlite3.DatabaseError as e:
        raise ValueError(f"SQL error: {e}")
    except pd.errors.DatabaseError as e:
        raise ValueError(f"SQL error: {e}")
    finally:
        conn.close()
