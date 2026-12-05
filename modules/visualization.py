import pandas as pd
import plotly.express as px
import streamlit as st

from utils.ui import show_chart, page_header

KINDS = ["Bar", "Line", "Scatter", "Histogram", "Box", "Pie", "Correlation heatmap"]
AGGS = {"Sum": "sum", "Average": "mean", "Median": "median", "Count": "count", "Max": "max", "Min": "min"}
NONE = "(none)"


def _low_card_index(df, cols, limit=30):
    """Index of the first column with few unique values (a good default for category pickers)."""
    for i, c in enumerate(cols):
        if df[c].nunique(dropna=True) <= limit:
            return i
    return 0


def _aggregate(df, x, y, agg, top_n):
    if agg == "Count" or y is None or y == x:
        out = df.groupby(x, dropna=False).size().reset_index(name="Count")
        ycol = "Count"
    else:
        out = df.groupby(x, dropna=False)[y].agg(AGGS[agg]).reset_index()
        ycol = y
    out = out.sort_values(ycol, ascending=False).head(top_n)
    out[x] = out[x].astype(str)
    return out, ycol


def render():
    df = st.session_state.df
    page_header("Interactive visualization", "Build charts from your data — pick a type, map columns, explore.")

    cols = df.columns.tolist()
    numeric = df.select_dtypes(include="number").columns.tolist()
    color_options = [NONE] + [c for c in cols if df[c].nunique(dropna=True) <= 30]

    kind = st.selectbox("Chart type", KINDS)
    fig = None

    if kind == "Bar":
        c1, c2, c3, c4 = st.columns(4)
        x = c1.selectbox("Category (X)", cols, index=_low_card_index(df, cols))
        y = c2.selectbox("Value (Y)", numeric, index=len(numeric) - 1) if numeric else None
        agg = c3.selectbox("Aggregation", list(AGGS) if numeric else ["Count"])
        top_n = c4.slider("Top categories", 3, 50, 15)
        data, ycol = _aggregate(df, x, y, agg, top_n)
        title = f"Number of rows by {x}" if ycol == "Count" else f"{agg} of {ycol} by {x}"
        fig = px.bar(data, x=x, y=ycol, title=title)

    elif kind == "Line":
        if not numeric:
            st.info("Line charts need at least one numeric column.")
        else:
            c1, c2, c3 = st.columns(3)
            x = c1.selectbox("X axis", cols)
            y = c2.selectbox("Y axis", numeric)
            color = c3.selectbox("Group by", color_options)
            data = df.sort_values(x)
            fig = px.line(data, x=x, y=y, color=None if color == NONE else color, title=f"{y} over {x}")

    elif kind == "Scatter":
        if len(numeric) < 2:
            st.info("Scatter plots need at least two numeric columns.")
        else:
            c1, c2, c3 = st.columns(3)
            x = c1.selectbox("X axis", numeric)
            y = c2.selectbox("Y axis", numeric, index=1)
            color = c3.selectbox("Color by", color_options)
            fig = px.scatter(df, x=x, y=y, color=None if color == NONE else color, opacity=0.8,
                             title=f"{y} vs {x}")

    elif kind == "Histogram":
        c1, c2, c3 = st.columns(3)
        x = c1.selectbox("Column", numeric or cols)
        bins = c2.slider("Bins", 5, 100, 30)
        color = c3.selectbox("Color by", color_options)
        fig = px.histogram(df, x=x, nbins=bins, color=None if color == NONE else color,
                           title=f"Distribution of {x}")

    elif kind == "Box":
        if not numeric:
            st.info("Box plots need at least one numeric column.")
        else:
            c1, c2 = st.columns(2)
            y = c1.selectbox("Value (Y)", numeric)
            group = c2.selectbox("Group by", color_options)
            fig = px.box(df, x=None if group == NONE else group, y=y,
                         title=f"{y}" + ("" if group == NONE else f" by {group}"))

    elif kind == "Pie":
        c1, c2, c3 = st.columns(3)
        names = c1.selectbox("Category", cols, index=_low_card_index(df, cols))
        value = c2.selectbox("Value", ["Count"] + numeric)
        top_n = c3.slider("Slices", 3, 20, 8)
        if value == "Count":
            data = df[names].astype(str).value_counts().reset_index()
            data.columns = [names, "Count"]
            vcol = "Count"
        else:
            data = df.groupby(names, dropna=False)[value].sum().reset_index()
            data[names] = data[names].astype(str)
            vcol = value
        data = data.sort_values(vcol, ascending=False)
        if len(data) > top_n:
            other = pd.DataFrame({names: ["Other"], vcol: [data[vcol].iloc[top_n:].sum()]})
            data = pd.concat([data.head(top_n), other], ignore_index=True)
        fig = px.pie(data, names=names, values=vcol, hole=0.35, title=f"{names} breakdown")
        fig.update_traces(textposition="inside", textinfo="percent")

    elif kind == "Correlation heatmap":
        if len(numeric) < 2:
            st.info("A correlation heatmap needs at least two numeric columns.")
        else:
            corr = df[numeric].corr().round(2)
            fig = px.imshow(corr, text_auto=True, aspect="auto", color_continuous_scale="RdBu_r",
                            zmin=-1, zmax=1, title="Correlation between numeric columns")

    if fig is not None:
        show_chart(fig)