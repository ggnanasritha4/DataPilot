import streamlit as st

from config.settings import APP_NAME, ASSETS_DIR, ai_provider

st.set_page_config(page_title=APP_NAME, page_icon="📊", layout="wide", initial_sidebar_state="expanded")

from modules import upload, overview, profiling, cleaning, ai_analyst, visualization, reports  # noqa: E402

css = (ASSETS_DIR / "style.css").read_text(encoding="utf-8")
st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)

PAGES = {
    "📂 Upload": upload,
    "🏠 Overview": overview,
    "🔎 Profiling": profiling,
    "🧹 Data Cleaning": cleaning,
    "🤖 AI Analyst": ai_analyst,
    "📈 Visualization": visualization,
    "📄 Reports": reports,
}

for key, default in (("df", None), ("original_df", None), ("undo_df", None),
                     ("source_name", ""), ("upload_key", None), ("flash", None)):
    st.session_state.setdefault(key, default)
st.session_state.setdefault("page", "📂 Upload")


def go_to(page):
    st.session_state.page = page


with st.sidebar:
    st.markdown(
        '<div class="dp-brand"><div class="logo">📊</div><div><div class="name">DataPilot</div>'
        '<div class="tag">AI-powered data analytics</div></div></div>',
        unsafe_allow_html=True,
    )
    st.write("")
    page = st.radio("WORKSPACE", list(PAGES), key="page")
    st.divider()

    df = st.session_state.df
    if df is not None:
        st.markdown(
            f'<div class="dp-card"><b>{st.session_state.source_name}</b><br>'
            f"<span>{len(df):,} rows × {len(df.columns)} columns</span></div>",
            unsafe_allow_html=True,
        )
    else:
        st.caption("No dataset loaded yet.")

    provider = ai_provider()
    chip = f'<span class="dp-chip on">AI: {provider}</span>' if provider else '<span class="dp-chip">AI: offline</span>'
    st.markdown(chip, unsafe_allow_html=True)
    st.caption("Supported: CSV · Excel · JSON · SQLite")

if page != "📂 Upload" and st.session_state.df is None:
    st.markdown('<div class="dp-hero"><h1>Upload a dataset first</h1>'
                "<p>This module needs data. Load a file to get started.</p></div>", unsafe_allow_html=True)
    st.button("Go to Upload", type="primary", on_click=go_to, args=("📂 Upload",))
else:
    PAGES[page].render()
