import pandas as pd
import plotly.express as px
import streamlit as st

from utils.data_processor import profile_data
from utils.ui import show_df, show_chart, page_header


def render():
    df = st.session_state.df
    page_header("Automatic data profiling", "Types, missing values, uniqueness and statistics for every column.")
    summary, numeric = profile_data(df)

    st.subheader("Column profile")
    show_df(
        summary,
        column_config={"Missing %": st.column_config.ProgressColumn("Missing %", min_value=0, max_value=100,
                                                                      format="%.1f%%")},
    )

    if not numeric.empty:
        st.subheader("Numeric statistics")
        show_df(numeric.round(3))

    st.subheader("Column detail")
    col = st.selectbox("Inspect a column", df.columns.tolist())
    s = df[col]
    c1, c2, c3 = st.columns(3)
    c1.metric("Type", str(s.dtype))
    c2.metric("Unique values", f"{s.nunique(dropna=True):,}")
    c3.metric("Missing", f"{int(s.isna().sum()):,}")
    if pd.api.types.is_numeric_dtype(s):
        show_chart(px.histogram(df, x=col, nbins=30, title=f"Distribution of {col}"))
    else:
        top = s.astype(str).value_counts().head(15).reset_index()
        top.columns = [col, "Count"]
        fig = px.bar(top, x="Count", y=col, orientation="h", title=f"Top values of {col}")
        fig.update_yaxes(autorange="reversed")
        show_chart(fig)

    mem = df.memory_usage(deep=True).sum() / 1024 ** 2
    st.caption(f"{len(df):,} rows · {len(df.columns)} columns · {mem:.2f} MB in memory")
