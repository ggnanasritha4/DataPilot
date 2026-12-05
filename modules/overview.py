import pandas as pd
import plotly.express as px
import streamlit as st

from utils.ui import show_df, show_chart, page_header


def render():
    df = st.session_state.df
    page_header("Overview", f"{st.session_state.source_name} — a quick look at what's inside.")

    total_cells = max(df.shape[0] * df.shape[1], 1)
    missing = int(df.isna().sum().sum())
    a, b, c, d, e = st.columns(5)
    a.metric("Rows", f"{len(df):,}")
    b.metric("Columns", len(df.columns))
    c.metric("Missing cells", f"{missing:,}")
    d.metric("Duplicate rows", f"{int(df.duplicated().sum()):,}")
    e.metric("Completeness", f"{100 - missing / total_cells * 100:.1f}%")

    tab_prev, tab_dist, tab_miss = st.tabs(["Preview", "Distribution", "Missing values"])

    with tab_prev:
        show_df(df.head(50))

    with tab_dist:
        nums = df.select_dtypes(include="number").columns.tolist()
        if nums:
            col = st.selectbox("Numeric column", nums)
            fig = px.histogram(df, x=col, nbins=30, title=f"Distribution of {col}")
            show_chart(fig)
        else:
            st.info("This dataset has no numeric columns.")

    with tab_miss:
        miss = df.isna().sum()
        miss = miss[miss > 0].sort_values(ascending=False).head(20)
        if miss.empty:
            st.success("No missing values 🎉")
        else:
            data = pd.DataFrame({"Column": miss.index.astype(str), "Missing": miss.values})
            fig = px.bar(data, x="Missing", y="Column", orientation="h", title="Columns with missing values")
            fig.update_yaxes(autorange="reversed")
            show_chart(fig)
