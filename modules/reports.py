import io
from xml.sax.saxutils import escape

import pandas as pd
import streamlit as st
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle

from utils.data_processor import profile_data
from utils.ui import show_df, page_header

EXCEL_MAX_ROWS = 1_048_575


@st.cache_data(show_spinner=False)
def excel_bytes(df):
    out = io.BytesIO()
    data = df.copy()
    for c in data.columns:  # Excel cannot store timezone-aware datetimes
        if isinstance(data[c].dtype, pd.DatetimeTZDtype):
            data[c] = data[c].dt.tz_localize(None)
    with pd.ExcelWriter(out, engine="openpyxl") as writer:
        data.to_excel(writer, index=False, sheet_name="Data")
    return out.getvalue()


def _table(rows, col_widths, header_bg="#25324f"):
    t = Table(rows, colWidths=col_widths, repeatRows=1)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor(header_bg)),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f2f5fb")]),
        ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#c8d0e0")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
    ]))
    return t


@st.cache_data(show_spinner=False)
def make_pdf(df, title="Data report"):
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=letter, leftMargin=0.7 * inch, rightMargin=0.7 * inch,
                            topMargin=0.7 * inch, bottomMargin=0.7 * inch, title=title)
    styles = getSampleStyleSheet()
    cell = ParagraphStyle("cell", parent=styles["BodyText"], fontSize=8, leading=10)
    story = [Paragraph("DataPilot — Data Report", styles["Title"]),
             Paragraph(escape(title), styles["Heading3"]), Spacer(1, 8)]

    kpis = [["Rows", "Columns", "Missing cells", "Duplicate rows"],
            [f"{len(df):,}", f"{len(df.columns):,}", f"{int(df.isna().sum().sum()):,}",
             f"{int(df.duplicated().sum()):,}"]]
    story += [_table(kpis, [1.7 * inch] * 4, "#3a5bd9"), Spacer(1, 14),
              Paragraph("Column profile", styles["Heading2"])]

    summary, numeric = profile_data(df)
    rows = [["Column", "Type", "Missing", "Missing %", "Unique"]]
    for col, r in summary.iterrows():
        rows.append([Paragraph(escape(str(col)), cell), str(r["Data type"]), int(r["Missing"]),
                     f"{r['Missing %']:.1f}", int(r["Unique"])])
    story.append(_table(rows, [2.5 * inch, 1.3 * inch, 0.9 * inch, 0.9 * inch, 0.9 * inch]))

    if not numeric.empty:
        story += [Spacer(1, 14), Paragraph("Numeric statistics", styles["Heading2"])]
        head = ["Column", "Mean", "Std", "Min", "Median", "Max"]
        rows = [head]
        for col, r in numeric.iterrows():
            rows.append([Paragraph(escape(str(col)), cell)] +
                        [f"{r[k]:.4g}" for k in ("mean", "std", "min", "50%", "max")])
        story.append(_table(rows, [2.0 * inch] + [1.0 * inch] * 5))

    doc.build(story)
    return buf.getvalue()


def render():
    df = st.session_state.df
    page_header("Export & reports", "Download the current dataset or a concise profiling report.")

    c1, c2, c3, c4 = st.columns(4)
    c1.download_button("⬇ CSV", df.to_csv(index=False).encode("utf-8"), "datapilot_export.csv", "text/csv")
    if len(df) <= EXCEL_MAX_ROWS:
        c2.download_button("⬇ Excel", excel_bytes(df), "datapilot_export.xlsx",
                           "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    else:
        c2.button("Excel (too many rows)", disabled=True)
    c3.download_button("⬇ JSON", df.to_json(orient="records", indent=2, date_format="iso").encode("utf-8"),
                       "datapilot_export.json", "application/json")
    c4.download_button("⬇ PDF report", make_pdf(df, st.session_state.source_name or "Dataset"),
                       "datapilot_report.pdf", "application/pdf", type="primary")

    st.subheader("Current data")
    show_df(df.head(20))
