import streamlit as st

from utils.data_processor import cleaning_suggestions, clean_dataframe
from utils.ui import show_df, page_header


def _apply():
    df = st.session_state.df
    new = clean_dataframe(df, st.session_state.clean_fill, st.session_state.clean_trim, st.session_state.clean_dedup)
    st.session_state.undo_df = df.copy()
    st.session_state.df = new
    st.session_state.flash = ("success", f"Cleaning applied: {len(df):,} → {len(new):,} rows.")


def _undo():
    if st.session_state.undo_df is not None:
        st.session_state.df = st.session_state.undo_df
        st.session_state.undo_df = None
        st.session_state.flash = ("success", "Last cleaning operation undone.")


def _reset():
    if st.session_state.original_df is not None:
        st.session_state.undo_df = st.session_state.df.copy()
        st.session_state.df = st.session_state.original_df.copy()
        st.session_state.flash = ("success", "Dataset reset to the originally uploaded version.")


def render():
    page_header("Data cleaning", "Choose changes, review the preview, then approve to apply. One-step undo is always available.")

    flash = st.session_state.get("flash")
    if flash:
        getattr(st, flash[0])(flash[1])
        st.session_state.flash = None

    df = st.session_state.df
    suggestions = cleaning_suggestions(df)
    if suggestions:
        st.subheader("Detected issues")
        show_df(suggestions, hide_index=True)
    else:
        st.success("No common cleaning issues detected.")

    st.subheader("Cleaning options")
    c1, c2, c3 = st.columns(3)
    fill = c1.checkbox("Fill missing values", True, key="clean_fill",
                       help="Numeric columns: median. Other columns: most common value.")
    trim = c2.checkbox("Trim spaces in text", True, key="clean_trim")
    dedup = c3.checkbox("Remove duplicate rows", False, key="clean_dedup")

    preview = clean_dataframe(df, fill, trim, dedup)
    m1, m2, m3 = st.columns(3)
    m1.metric("Rows", f"{len(preview):,}", delta=f"{len(preview) - len(df):,}" if len(preview) != len(df) else None,
              delta_color="off")
    m2.metric("Missing cells (after)", f"{int(preview.isna().sum().sum()):,}",
              delta=f"{int(preview.isna().sum().sum() - df.isna().sum().sum()):,}"
              if int(preview.isna().sum().sum()) != int(df.isna().sum().sum()) else None,
              delta_color="inverse")
    m3.metric("Duplicate rows (after)", f"{int(preview.duplicated().sum()):,}")

    st.subheader("Preview")
    show_df(preview.head(15))

    b1, b2, b3, _ = st.columns([1.2, 1.2, 1.2, 2])
    b1.button("Approve and apply", type="primary", on_click=_apply)
    b2.button("Undo last cleaning", disabled=st.session_state.undo_df is None, on_click=_undo)
    b3.button("Reset to original", on_click=_reset)
