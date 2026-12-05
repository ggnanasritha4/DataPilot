import re

import streamlit as st

from config.settings import SQL_ROW_LIMIT, ai_provider
from utils.ai_engine import ask_ai
from utils.sql_engine import run_safe_sql, extract_sql
from utils.ui import show_df, page_header

SUGGESTIONS = [
    "Summarize this dataset and point out notable patterns.",
    "Which columns look like data-quality problems, and why?",
    "Which numeric columns appear most related to each other?",
]


def build_context(df):
    dtypes = ", ".join(f"{c} ({t})" for c, t in df.dtypes.astype(str).items())
    try:
        stats = df.describe(include="all").T.to_string()
    except Exception:
        stats = "(summary unavailable)"
    return (f"Shape: {df.shape[0]} rows x {df.shape[1]} columns\nColumns: {dtypes}\n\n"
            f"Sample rows:\n{df.head(8).to_string()}\n\nSummary statistics:\n{stats}")


def answer_with_data(question, df):
    """Write SQL for the question, run it on the data, then have the AI explain the real result."""
    context = build_context(df)
    sql = extract_sql(ask_ai(question, context, mode="sql"))
    used_sql, table = None, None
    if re.match(r"\s*(select|with)\b", sql, re.I):
        try:
            table = run_safe_sql(df, sql)
            used_sql = sql
        except Exception:
            table = None
    if table is not None:
        ctx = (f"SQL that was run:\n{used_sql}\n\nQuery result ({len(table)} rows, first 50 shown):\n"
               f"{table.head(50).to_string(index=False)}\n\n{context}")
        answer = ask_ai(question + "\n\nAnswer using the query result above and state the key numbers.", ctx)
    else:
        answer = ask_ai(question, context)
    return {"answer": answer, "sql": used_sql, "table": table}


def _set_question(text):
    st.session_state.ai_q = text


def render():
    df = st.session_state.df
    page_header("AI analyst & SQL assistant",
                "Ask questions in plain English, or write read-only SQL against your dataset.")
    st.session_state.setdefault("ai_answer", None)
    st.session_state.setdefault("sql_result", None)
    st.session_state.setdefault("sql_query", "SELECT * FROM dataset LIMIT 10")
    provider = ai_provider()

    tab_ai, tab_sql = st.tabs(["💬 Ask AI", "🧮 SQL assistant"])

    with tab_ai:
        if not provider:
            st.warning("No AI key found. Add `GROQ_API_KEY` or `GEMINI_API_KEY` to your `.env` file and restart. "
                       "Everything else in DataPilot works without it.")
        st.caption("Try one of these:")
        cols = st.columns(len(SUGGESTIONS))
        for col, text in zip(cols, SUGGESTIONS):
            col.button(text, key=f"sg_{text[:12]}", on_click=_set_question, args=(text,))
        question = st.text_area("Your question", key="ai_q", height=110,
                                placeholder="e.g. What are the top 5 categories by total revenue?")
        if st.button("Ask AI", type="primary", disabled=not question.strip() or not provider):
            with st.spinner("Analyzing your data..."):
                st.session_state.ai_answer = answer_with_data(question, df)
        res = st.session_state.ai_answer
        if isinstance(res, str):  # answer saved by an older version of the app
            res = {"answer": res, "sql": None, "table": None}
        if res:
            st.markdown("#### Answer")
            if res["answer"].startswith("AI request failed"):
                st.error(res["answer"])
            else:
                st.markdown(res["answer"])
            if res["sql"]:
                with st.expander("How this was calculated (SQL and result)"):
                    st.code(res["sql"], language="sql")
                    show_df(res["table"])

    with tab_sql:
        st.caption(f"Table name: `dataset` · Read-only SELECT / WITH only · Maximum {SQL_ROW_LIMIT} rows")
        with st.expander("Available columns"):
            st.code(", ".join(f'"{c}"' for c in df.columns), language="text")

        if provider:
            nl = st.text_input("Describe the query you want (AI will write the SQL)", key="nl_sql",
                               placeholder="average of each numeric column grouped by category")
            if st.button("Generate SQL with AI", disabled=not nl.strip()):
                with st.spinner("Writing SQL..."):
                    sql = extract_sql(ask_ai(nl, build_context(df), mode="sql"))
                if re.match(r"\s*(select|with)\b", sql, re.I):
                    st.session_state.sql_query = sql  # safe: the editor below is created after this line
                    st.session_state.sql_result = None
                else:
                    st.warning(f"The AI did not return a valid query: {sql[:300]}")

        query = st.text_area("SQLite query", key="sql_query", height=130)
        if st.button("Run SQL", type="primary"):
            try:
                st.session_state.sql_result = run_safe_sql(df, query)
            except Exception as e:
                st.session_state.sql_result = None
                st.error(str(e))

        result = st.session_state.sql_result
        if result is not None:
            st.success(f"{len(result):,} rows returned")
            show_df(result)
            st.download_button("Download result as CSV", result.to_csv(index=False).encode("utf-8"),
                               "sql_result.csv", "text/csv")