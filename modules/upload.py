import streamlit as st

from utils.data_loader import (SUPPORTED, file_kind, excel_sheets, sqlite_tables, load_dataframe)
from utils.ui import show_df, page_header


def _go_overview():
    st.session_state.page = "🏠 Overview"


def _clear():
    for k in ("df", "original_df", "undo_df", "upload_key", "sql_result", "ai_answer"):
        st.session_state[k] = None
    st.session_state.source_name = ""
    st.session_state.uploader_n = st.session_state.get("uploader_n", 0) + 1  # resets the file widget


def render():
    page_header("Data workspace", "Import a dataset to begin exploring, cleaning and analyzing it.")
    f = st.file_uploader("Drop a file here or browse", type=SUPPORTED,
                         key=f"uploader_{st.session_state.get('uploader_n', 0)}",
                         help="CSV, Excel (.xlsx/.xls), JSON / JSON Lines, or a SQLite database.")

    just_loaded = False
    if f is not None:
        data = f.getvalue()
        sig = (f.name, len(data))
        try:
            kind = file_kind(f.name)
            option = None
            label = f.name
            if kind == "excel":
                sheets = excel_sheets(data)
                if len(sheets) > 1:
                    option = st.selectbox("Sheet", sheets, key=f"opt_{sig}")
                else:
                    option = sheets[0]
                if len(sheets) > 1:
                    label = f"{f.name} · {option}"
            elif kind == "sqlite":
                tables = sqlite_tables(data)
                option = st.selectbox("Table", tables, key=f"opt_{sig}") if len(tables) > 1 else tables[0]
                label = f"{f.name} · {option}"

            key = (sig, option)
            # Only (re)load when the file or sheet/table changes, so cleaning is never overwritten by reruns.
            if st.session_state.upload_key != key:
                df = load_dataframe(kind, data, option)
                st.session_state.df = df
                st.session_state.original_df = df.copy()
                st.session_state.undo_df = None
                st.session_state.source_name = label
                st.session_state.upload_key = key
                st.session_state.sql_result = None
                st.session_state.ai_answer = None
                st.session_state.toast = f"Loaded {len(df):,} rows"
                just_loaded = True
        except Exception as e:
            st.error(f"Could not load file: {e}")

    if just_loaded:
        st.rerun()  # redraw so the sidebar shows the new dataset immediately

    if st.session_state.get("toast"):
        st.toast(st.session_state.toast, icon="✅")
        st.session_state.toast = None

    df = st.session_state.df
    if df is None:
        st.info("No dataset yet — upload a file above to unlock the other workspaces.")
        return

    c1, c2, c3 = st.columns(3)
    c1.metric("Rows", f"{len(df):,}")
    c2.metric("Columns", len(df.columns))
    c3.metric("Source", st.session_state.source_name[:24] or "—")

    st.subheader("Current dataset")
    show_df(df.head(20))

    b1, b2, _ = st.columns([1, 1, 3])
    b1.button("Continue to Overview →", type="primary", on_click=_go_overview)
    b2.button("Clear dataset", on_click=_clear)