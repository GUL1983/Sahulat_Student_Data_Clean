"""Before/after report for the last cleaning run."""

from __future__ import annotations

import streamlit as st

from application.components.cards import metric_row
from application.components.charts import comparison_chart
from application.components.feedback import empty_state, require_dataset
from application.components.tables import download_table, show_table
from application.dependencies import get_app
from application.navigation import CLEANING
from utilities.formatting import format_int

app = get_app()

st.subheader("Cleaning report")
st.caption(
    "What changed, why it changed, and the evidence to attach to the cleaned file."
)

if not require_dataset(app):
    st.stop()

context = app.context
report = context.cleaning_report

if report is None:
    empty_state(
        "No cleaning report yet",
        "Run the cleaning step once and the before/after comparison, action log "
        "and download options will appear here.",
        CLEANING,
        "Go to the cleaning page",
        icon="🧾",
    )
    st.stop()

comparison = report.comparison

metric_row(
    [
        {
            "label": "Score before",
            "value": f"{report.score_before:.1f}",
        },
        {
            "label": "Score after",
            "value": f"{report.score_after:.1f}",
            "delta": f"{report.score_after - report.score_before:+.1f}",
        },
        {
            "label": "Changes applied",
            "value": format_int(report.total_changes),
        },
        {
            "label": "Duration",
            "value": f"{report.duration_seconds:.2f}s",
        },
    ]
)

st.write("")
st.markdown("#### Summary")
if comparison:
    show_table(comparison.summary_frame(), key="report_summary")
    st.write("")
    st.markdown("#### Before vs after")
    comparison_chart(comparison)
else:
    st.info("This run has no comparison data.")

st.write("")
left, right = st.columns(2)
with left:
    st.markdown("#### Cleaning steps")
    show_table(report.actions_frame(), height=340, key="report_actions")
with right:
    st.markdown("#### Options used")
    show_table(report.config_frame(), height=340, key="report_options")

if comparison and comparison.column_deltas:
    st.write("")
    st.markdown("#### Column-level changes")
    show_table(comparison.column_frame(), height=320, key="report_columns")

if report.notes:
    st.write("")
    st.markdown("#### Notes")
    for note in report.notes:
        st.markdown(f"- {note}")

st.write("")
st.markdown("#### Download the report")
st.caption(
    "The Markdown and HTML versions are readable documents; the JSON version is "
    "machine-readable for archiving or further processing."
)
first, second, third = st.columns(3)
with first:
    st.download_button(
        "Markdown",
        data=app.controller.report_markdown().encode("utf-8"),
        file_name="cleaning_report.md",
        mime="text/markdown",
        icon=":material/description:",
        width="stretch",
    )
with second:
    st.download_button(
        "HTML",
        data=app.controller.report_html().encode("utf-8"),
        file_name="cleaning_report.html",
        mime="text/html",
        icon=":material/language:",
        width="stretch",
    )
with third:
    st.download_button(
        "JSON",
        data=app.controller.report_json().encode("utf-8"),
        file_name="cleaning_report.json",
        mime="application/json",
        icon=":material/data_object:",
        width="stretch",
    )

st.write("")
if comparison:
    download_table(
        comparison.summary_frame(),
        file_name="cleaning_summary.csv",
        label="Download the summary table as CSV",
        key="report_summary_download",
    )
