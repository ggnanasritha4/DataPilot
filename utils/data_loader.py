import io
import json
import os
import sqlite3
import tempfile

import pandas as pd

SUPPORTED = ["csv", "xlsx", "xls", "json", "db", "sqlite", "sqlite3"]


def file_kind(name):
    n = name.lower()
    if n.endswith(".csv"):
        return "csv"
    if n.endswith((".xlsx", ".xls")):
        return "excel"
    if n.endswith(".json"):
        return "json"
    if n.endswith((".db", ".sqlite", ".sqlite3")):
        return "sqlite"
    raise ValueError("Unsupported file type. Upload CSV, Excel, JSON, or SQLite.")


def _flatten_unhashable(df):
    """Turn list/dict cells (from nested JSON) into text so profiling and SQL work."""
    for col in df.columns:
        if df[col].dtype == object:
            sample = df[col].dropna().head(200)
            if sample.map(lambda v: isinstance(v, (list, dict, set))).any():
                df[col] = df[col].map(
                    lambda v: json.dumps(v, default=str) if isinstance(v, (list, dict, set)) else v
                )
    return df


def _finalize(df):
    df = df.copy()
    df.columns = [str(c).strip() or f"column_{i}" for i, c in enumerate(df.columns)]
    # Make duplicate column names unique so the app does not break.
    seen = {}
    cols = []
    for c in df.columns:
        if c in seen:
            seen[c] += 1
            cols.append(f"{c}_{seen[c]}")
        else:
            seen[c] = 0
            cols.append(c)
    df.columns = cols
    return _flatten_unhashable(df)


def read_csv_bytes(data):
    last_error = None
    for enc in ("utf-8-sig", "utf-8", "cp1252", "latin-1"):
        try:
            return pd.read_csv(io.BytesIO(data), sep=None, engine="python", encoding=enc)
        except UnicodeDecodeError as e:
            last_error = e
        except pd.errors.EmptyDataError:
            raise ValueError("The CSV file is empty.")
    raise ValueError(f"Could not decode the CSV file: {last_error}")


def read_json_bytes(data):
    text = data.decode("utf-8-sig")
    try:
        raw = json.loads(text)
    except json.JSONDecodeError:
        # Support JSON Lines (one record per line).
        try:
            return pd.read_json(io.StringIO(text), lines=True)
        except ValueError as e:
            raise ValueError(f"Invalid JSON: {e}")
    if isinstance(raw, list):
        return pd.json_normalize(raw)
    if isinstance(raw, dict):
        for key in ("data", "records", "rows", "items", "results"):
            if isinstance(raw.get(key), list):
                return pd.json_normalize(raw[key])
        return pd.json_normalize(raw)
    raise ValueError("JSON must contain an object or a list of records.")


def excel_sheets(data):
    return pd.ExcelFile(io.BytesIO(data)).sheet_names


def read_excel_bytes(data, sheet=0):
    return pd.read_excel(io.BytesIO(data), sheet_name=sheet)


def _with_sqlite(data, fn):
    # mkstemp + close works on Windows too (an open NamedTemporaryFile cannot be reopened there).
    fd, path = tempfile.mkstemp(suffix=".sqlite")
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
        conn = sqlite3.connect(path)
        try:
            return fn(conn)
        finally:
            conn.close()
    finally:
        try:
            os.remove(path)
        except OSError:
            pass


def sqlite_tables(data):
    def run(conn):
        rows = conn.execute(
            "SELECT name FROM sqlite_master WHERE type IN ('table','view') "
            "AND name NOT LIKE 'sqlite_%' ORDER BY name"
        ).fetchall()
        return [r[0] for r in rows]

    try:
        tables = _with_sqlite(data, run)
    except sqlite3.DatabaseError as e:
        raise ValueError(f"Not a valid SQLite database: {e}")
    if not tables:
        raise ValueError("The SQLite database contains no tables.")
    return tables


def read_sqlite_table(data, table):
    safe = table.replace('"', '""')
    return _with_sqlite(data, lambda conn: pd.read_sql_query(f'SELECT * FROM "{safe}"', conn))


def load_dataframe(kind, data, option=None):
    """Load bytes into a cleaned dataframe. `option` is the sheet/table name when relevant."""
    if kind == "csv":
        df = read_csv_bytes(data)
    elif kind == "excel":
        df = read_excel_bytes(data, option if option is not None else 0)
    elif kind == "json":
        df = read_json_bytes(data)
    elif kind == "sqlite":
        df = read_sqlite_table(data, option)
    else:
        raise ValueError("Unsupported file type.")
    if df.empty and len(df.columns) == 0:
        raise ValueError("No data found in this file.")
    return _finalize(df)
