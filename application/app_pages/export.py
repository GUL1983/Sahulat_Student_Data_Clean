"""Download the cleaned dataset and its report."""

from __future__ import annotations

import streamlit as st

from application.components.cards import metric_row
from application.components.feedback import require_dataset, show_error
from application.dependencies import get_app
from application.navigation import CLEANING
from classes.models.student_schema import StudentSchema
from utilities.exceptions import AppError
from utilities.formatting import format_bytes, format_int

app = get_app()

st.subheader("Export dataset")
st.caption(
    "Download the current working data. Excel workbooks can also carry the "
    "cleaning report and the remaining validation issues as extra sheets."
)

if not require_dataset(app):
    st.stop()

context = app.context
report, validation = app.controller.analyze()

if not context.is_cleaned:
    st.warning(
        "This dataset has not been cleaned yet. The export will contain the "
        "schema-mapped upload as it is now.",
        icon="⚠️",
    )

format_labels = {
    "xlsx": "Excel workbook (.xlsx)",
    "csv": "CSV file (.csv)",
}
formats = app.controller.export_formats()
export_format = st.radio(
    "File format",
    formats,
    format_func=lambda value: format_labels.get(value, value),
    horizontal=True,
)
include_report = st.checkbox(
    "Include the cleaning report and validation issues",
    value=True,
    help="Adds extra sheets to the Excel workbook. CSV exports contain data only.",
)

payload_key = (
    export_format,
    include_report,
    context.cleaned_at,
    context.row_count,
    context.column_count,
)
if st.session_state.get("sahulat_export_key") != payload_key:
    try:
        with st.spinner("Preparing the download…"):
            payload = app.controller.export(export_format, include_report)
    except AppError as exc:
        show_error(exc)
        st.stop()
    st.session_state["sahulat_export_payload"] = payload
    st.session_state["sahulat_export_key"] = payload_key

payload = st.session_state.get("sahulat_export_payload")
if payload is None:
    st.stop()

metric_row(
    [
        {"label": "Rows", "value": format_int(context.row_count)},
        {"label": "Columns", "value": format_int(context.column_count)},
        {"label": "File size", "value": format_bytes(payload.size)},
        {
            "label": "Quality score",
            "value": f"{report.quality_score:.1f}",
            "delta": report.grade,
            "delta_color": "off",
        },
    ]
)

st.write("")
st.download_button(
    f"Download {payload.label}",
    data=payload.data,
    file_name=payload.file_name,
    mime=payload.mime,
    type="primary",
    icon=":material/download:",
    width="stretch",
)

st.write("")
st.markdown("#### Readiness checklist")
missing_required = StudentSchema.missing_required(context.working_df.columns)
checks = [
    ("Required columns are present", not missing_required),
    ("No duplicate rows remain", report.duplicate_rows == 0),
    ("No missing values remain", report.missing_cells == 0),
    ("No invalid values remain", report.invalid_cells == 0),
]
for label, passed in checks:
    st.markdown(f"{'✅' if passed else '⚠️'} {label}")

if missing_required:
    st.error("Missing required columns: " + ", ".join(missing_required))
if report.missing_cells:
    st.caption(
        f"{format_int(report.missing_cells)} cells are still empty. Identity "
        "fields such as student ID, name, e-mail and phone are never invented."
    )
if report.invalid_cells:
    st.caption(
        f"{format_int(report.invalid_cells)} validation issues remain — review "
        "them on the quality page before sharing the file."
    )

st.write("")
left, right = st.columns(2)
with left:
    st.page_link(
        "application/app_pages/quality.py",
        label="Review remaining issues",
        icon=":material/fact_check:",
    )
with right:
    if context.is_cleaned:
        st.page_link(
            "application/app_pages/report.py",
            label="Download the cleaning report",
            icon=":material/description:",
        )
    else:
        st.page_link(
            CLEANING,
            label="Clean the data first",
            icon=":material/cleaning_services:",
        )

st.caption(
    f"Source: {context.source_label} · "
    f"{format_int(validation.total)} validation issues in the current data"
)
