"""Small helpers that keep the UI code compatible across Streamlit versions."""
import streamlit as st
from streamlit.errors import StreamlitAPIException


def _stretch(fn, *args, **kwargs):
    # Newer Streamlit uses width="stretch"; older versions use use_container_width=True.
    try:
        return fn(*args, width="stretch", **kwargs)
    except (TypeError, StreamlitAPIException):
        return fn(*args, use_container_width=True, **kwargs)


def show_df(data, **kwargs):
    return _stretch(st.dataframe, data, **kwargs)


def show_chart(fig, **kwargs):
    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter, Segoe UI, sans-serif", color="#e7edf7"),
        margin=dict(l=20, r=20, t=60, b=20),
        colorway=["#6c8cff", "#4fd1c5", "#f6ad55", "#fc8181", "#b794f4", "#68d391", "#f687b3"],
    )
    return _stretch(st.plotly_chart, fig, **kwargs)


def page_header(title, subtitle=""):
    html = f'<div class="dp-hero"><h1>{title}</h1>'
    if subtitle:
        html += f"<p>{subtitle}</p>"
    html += "</div>"
    st.markdown(html, unsafe_allow_html=True)
