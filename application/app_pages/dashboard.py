"""Landing page: a health overview of the loaded dataset."""

from __future__ import annotations

import streamlit as st

from application.components.cards import metric_row, score_badge
from application.components.charts import missing_chart, score_components_chart
from application.components.feedback import empty_state
from application.dependencies import get_app
from application.navigation import CLEANING, PREVIEW, QUALITY, UPLOAD
from utilities.constants import APP_NAME, APP_SUBTITLE
from utilities.formatting import format_int, format_pct

app = get_app()

st.subheader("Dashboard")
st.caption("A health check of the current dataset and the next recommended step.")

if not app.has_data:
    with st.container(key="sahulat_hero"):
        st.markdown(f"## {APP_NAME} · {APP_SUBTITLE}")
        st.write(
            "Upload a messy school export, understand exactly what is wrong with "
            "it, clean a copy, and download a tidy dataset — without ever "
            "overwriting the original file."
        )

    feature_columns = st.columns(3)
    features = [
        (
            "🔍",
            "Understand",
            "Quality score, missing-value map, duplicate review and "
            "cell-level validation for every student column.",
        ),
        (
            "🧹",
            "Clean safely",
            "Column mapping, whitespace, types, categories, invalid values, "
            "missing data and duplicates — each step logged.",
        ),
        (
            "📦",
            "Export with evidence",
            "Formatted Excel or CSV, plus a before/after report you can "
            "share with the school office.",
        ),
    ]
    for column, (icon, title, text) in zip(feature_columns, features):
        with column, st.container(border=True):
            st.markdown(f"### {icon} {title}")
            st.write(text)

    empty_state(
        "Start with a file",
        "CSV and Excel workbooks are supported. The bundled sample dataset is "
        "deliberately messy, so you can try every cleaning feature immediately.",
        UPLOAD,
        "Upload data or load the sample",
    )
    st.stop()

context = app.context
report, validation = app.controller.analyze()

score_delta = None
if context.is_cleaned and context.quality_before is not None:
    improvement = report.quality_score - context.quality_before.quality_score
    score_delta = f"{improvement:+.1f} after cleaning"

metric_row(
    [
        {
            "label": "Students",
            "value": format_int(report.row_count),
            "help": "Rows in the current working dataset.",
        },
        {
            "label": "Columns",
            "value": format_int(report.column_count),
            "help": "Columns after schema mapping and cleaning.",
        },
        {
            "label": "Quality score",
            "value": f"{report.quality_score:.1f}",
            "delta": score_delta,
            "help": "Weighted completeness, uniqueness, validity and consistency.",
        },
        {
            "label": "Open issues",
            "value": format_int(validation.total),
            "delta": f"{validation.error_count} errors",
            "delta_color": "inverse",
            "help": "Validation problems found in the current data.",
        },
    ]
)

st.write("")
score_badge(report)

steps = ["Uploaded", "Analysed", "Cleaned"]
stage_index = 2 if context.is_cleaned else 1
st.progress(
    (stage_index + 1) / len(steps),
    text=f"Step {stage_index + 1} of {len(steps)} · {steps[stage_index]}",
)

left, right = st.columns(2)
with left:
    st.markdown("#### Score breakdown")
    score_components_chart(report)
with right:
    st.markdown("#### Missing values by column")
    missing_chart(report)

if context.is_cleaned and context.cleaning_report:
    st.write("")
    st.markdown("#### Last cleaning run")
    comparison = context.cleaning_report.comparison
    if comparison:
        metric_row(
            [
                {
                    "label": "Rows removed",
                    "value": format_int(abs(min(comparison.rows_delta, 0))),
                },
                {
                    "label": "Missing fixed",
                    "value": format_int(abs(min(comparison.missing_delta, 0))),
                },
                {
                    "label": "Duplicates removed",
                    "value": format_int(abs(min(comparison.duplicate_delta, 0))),
                },
                {
                    "label": "Invalid fixed",
                    "value": format_int(abs(min(comparison.invalid_delta, 0))),
                },
            ]
        )
    st.page_link(
        "application/app_pages/report.py",
        label="Open the full cleaning report",
        icon=":material/description:",
    )

st.write("")
st.markdown("#### Where to next")
links = st.columns(4)
with links[0]:
    st.page_link(UPLOAD, label="Upload another file", icon=":material/upload_file:")
with links[1]:
    st.page_link(PREVIEW, label="Browse the data", icon=":material/table_view:")
with links[2]:
    st.page_link(QUALITY, label="Inspect quality", icon=":material/fact_check:")
with links[3]:
    st.page_link(CLEANING, label="Clean the data", icon=":material/cleaning_services:")

st.caption(
    f"Missing cells: {format_int(report.missing_cells)} "
    f"({format_pct(report.missing_pct)}) · "
    f"Duplicate rows: {format_int(report.duplicate_rows)} "
    f"({format_pct(report.duplicate_pct)})"
)
