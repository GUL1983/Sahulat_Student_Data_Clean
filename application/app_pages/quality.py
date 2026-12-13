"""Inspect quality metrics, column profiles and validation issues."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from application.components.cards import metric_row, score_badge
from application.components.charts import (
    distribution_chart,
    issues_chart,
    missing_chart,
    score_components_chart,
)
from application.components.feedback import require_dataset
from application.components.tables import download_table, show_table
from application.dependencies import get_app
from classes.analysis.duplicate_detector import DuplicateDetector
from utilities.constants import SEVERITY_ORDER
from utilities.formatting import format_int, format_pct

app = get_app()

st.subheader("Quality analysis")
st.caption(
    "A cell-level view of what is missing, duplicated or invalid. Nothing here "
    "changes the data — it only reports what was found."
)

if not require_dataset(app):
    st.stop()

context = app.context
report, validation = app.controller.analyze()

score_badge(report)
st.write("")

metric_row(
    [
        {
            "label": "Missing cells",
            "value": format_int(report.missing_cells),
            "delta": format_pct(report.missing_pct),
            "delta_color": "inverse",
        },
        {
            "label": "Duplicate rows",
            "value": format_int(report.duplicate_rows),
            "delta": format_pct(report.duplicate_pct),
            "delta_color": "inverse",
        },
        {
            "label": "Invalid values",
            "value": format_int(report.invalid_cells),
            "help": f"{format_int(report.checked_cells)} cells were checked.",
        },
        {
            "label": "Type mismatches",
            "value": format_int(report.type_issues),
            "help": "Cells that do not match the type their column promises.",
        },
    ]
)

overview, columns_tab, issues_tab, duplicates_tab = st.tabs(
    ["Overview", "Column profiles", "Validation issues", "Possible duplicates"]
)

with overview:
    left, right = st.columns(2)
    with left:
        st.markdown("#### Score components")
        score_components_chart(report)
    with right:
        st.markdown("#### Most incomplete columns")
        missing_chart(report)

    st.write("")
    st.markdown("#### Category distributions")
    categorical = [
        column
        for column in ("gender", "class", "section", "city")
        if column in context.working_df.columns
    ]
    if categorical:
        chosen = st.selectbox("Column", categorical, key="quality_distribution_column")
        distribution_chart(context.working_df, chosen)
    else:
        st.caption("No categorical columns are available.")

with columns_tab:
    profiles = report.to_frame()
    show_table(profiles, height=460, key="quality_profiles")
    download_table(
        profiles,
        file_name="column_profiles.csv",
        label="Download column profiles",
        key="quality_profiles_download",
    )

with issues_tab:
    left, right = st.columns(2)
    severities = ["All", *SEVERITY_ORDER]
    severity = left.selectbox("Severity", severities, key="quality_severity")
    column_counts = validation.by_column()
    column_options = ["All", *column_counts]
    column = right.selectbox("Column", column_options, key="quality_column")

    filtered = validation.filtered(
        severity=None if severity == "All" else severity,
        column=None if column == "All" else column,
    )
    st.caption(
        f"{format_int(filtered.total)} issues · "
        f"{format_int(validation.error_count)} errors · "
        f"{format_int(validation.warning_count)} warnings"
    )
    if filtered.total:
        issues_frame = filtered.to_frame()
        show_table(issues_frame, height=420, key="quality_issues")
        download_table(
            issues_frame,
            file_name="validation_issues.csv",
            label="Download these issues",
            key="quality_issues_download",
        )
    else:
        st.success("No issues match the selected filters.", icon="✅")

    st.write("")
    st.markdown("#### Issues by rule")
    issues_chart(validation)

with duplicates_tab:
    detector = DuplicateDetector()
    findings = detector.detect(context.working_df, fuzzy=True)

    metric_row(
        [
            {"label": "Exact duplicate rows", "value": format_int(findings.exact_rows)},
            {"label": "Repeated student IDs", "value": format_int(findings.key_rows)},
            {"label": "Name clusters", "value": format_int(len(findings.fuzzy_groups))},
        ],
        columns=3,
    )

    st.write("")
    st.caption(
        "Name clusters are suggestions only: two students can genuinely share a "
        "similar name. Nothing is deleted from this page."
    )
    if findings.fuzzy_groups:
        rows = []
        frame = context.working_df
        for group_number, indices in enumerate(findings.fuzzy_groups, start=1):
            for index in indices:
                if index not in frame.index:
                    continue
                record = frame.loc[index]
                rows.append(
                    {
                        "Group": group_number,
                        "Row": int(index) + 1,
                        "Student ID": record.get("student_id", "—"),
                        "Name": record.get("full_name", "—"),
                        "E-mail": record.get("email", "—"),
                    }
                )
        if rows:
            show_table(pd.DataFrame(rows), height=320, key="quality_fuzzy")
        else:
            st.info("No near-duplicate names were found.")
    else:
        st.info("No near-duplicate names were found.")
