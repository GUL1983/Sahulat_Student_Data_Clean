"""Choose, preview and apply the cleaning steps."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from application.components.cards import metric_row
from application.components.feedback import require_dataset, show_error
from application.components.tables import show_table
from application.dependencies import get_app
from application.navigation import REPORT
from classes.models.cleaning_config import (
    MISSING_STRATEGIES,
    MISSING_STRATEGY_LABELS,
    OUTLIER_ACTIONS,
    CleaningConfig,
)
from utilities.exceptions import AppError
from utilities.formatting import format_int, format_pct

app = get_app()

st.subheader("Clean data")
st.caption(
    "Every option below runs on a copy of the data. Preview the impact first, "
    "then apply — the original upload is never overwritten."
)

if not require_dataset(app):
    st.stop()

context = app.context
current_report, current_validation = app.controller.analyze()

metric_row(
    [
        {"label": "Rows", "value": format_int(context.row_count)},
        {"label": "Missing cells", "value": format_int(current_report.missing_cells)},
        {"label": "Duplicate rows", "value": format_int(current_report.duplicate_rows)},
        {
            "label": "Quality score",
            "value": f"{current_report.quality_score:.1f}",
            "delta": current_report.grade,
            "delta_color": "off",
        },
    ]
)

st.write("")

with st.form("cleaning_options"):
    st.markdown("#### Structure and text")
    first, second, third = st.columns(3)
    standardize_columns = first.toggle(
        "Standardise column names",
        value=True,
        help="Rename headers to the canonical snake_case student schema.",
    )
    trim_whitespace = second.toggle(
        "Trim whitespace",
        value=True,
        help="Remove padding, double spaces and non-breaking spaces.",
    )
    standardize_case = third.toggle(
        "Standardise text case",
        value=True,
        help="Title-case names and cities, lower-case e-mail addresses.",
    )

    first, second, third = st.columns(3)
    coerce_types = first.toggle(
        "Correct data types",
        value=True,
        help="Turn numeric and date text into real numbers and dates.",
    )
    normalize_categories = second.toggle(
        "Normalise categories",
        value=True,
        help="Map 'M', 'male' and 'Boy' to Male, 'Class 9' to 9, and so on.",
    )
    correct_values = third.toggle(
        "Correct invalid values",
        value=True,
        help="Clear impossible e-mails, ages, marks and dates.",
    )

    st.markdown("#### Missing values")
    fill_missing = st.toggle(
        "Handle missing values",
        value=True,
        help="Fill, drop or leave missing cells according to the strategy.",
    )
    first, second = st.columns(2)
    missing_strategy = first.selectbox(
        "Strategy",
        list(MISSING_STRATEGIES),
        format_func=lambda key: MISSING_STRATEGY_LABELS.get(key, key),
        index=0,
    )
    missing_threshold = second.slider(
        "Drop columns above (% missing)",
        min_value=10,
        max_value=100,
        value=60,
        step=5,
    )
    first, second = st.columns(2)
    fill_constant = first.text_input("Fill constant", value="Unknown")
    drop_missing_identity = second.toggle(
        "Drop rows without a student ID or name",
        value=True,
        help="Identity fields are never invented, so empty ones are removed.",
    )

    st.markdown("#### Duplicates, ranges and outliers")
    first, second, third = st.columns(3)
    remove_duplicates = first.toggle("Remove duplicate records", value=True)
    duplicate_keep = second.selectbox(
        "Keep which copy",
        ["first", "last"],
        index=0,
        format_func=str.title,
    )
    marks_out_of_range = third.radio(
        "Out-of-range marks",
        ["null", "clip"],
        format_func=lambda value: "Clear value" if value == "null" else "Clip to limit",
        horizontal=True,
    )

    first, second = st.columns(2)
    handle_outliers = first.toggle(
        "Handle statistical outliers",
        value=False,
        help="Uses the 1.5 × inter-quartile range rule on marks, attendance and age.",
    )
    outlier_action = second.radio(
        "Outlier action",
        list(OUTLIER_ACTIONS),
        format_func=lambda value: "Flag only" if value == "flag" else "Clip to range",
        horizontal=True,
        disabled=not handle_outliers,
    )

    preview_clicked = st.form_submit_button(
        "Preview changes",
        icon=":material/preview:",
        width="stretch",
    )
    apply_clicked = st.form_submit_button(
        "Apply cleaning",
        type="primary",
        icon=":material/cleaning_services:",
        width="stretch",
    )

config = CleaningConfig(
    standardize_columns=standardize_columns,
    trim_whitespace=trim_whitespace,
    standardize_case=standardize_case,
    coerce_types=coerce_types,
    normalize_categories=normalize_categories,
    correct_values=correct_values,
    fill_missing=fill_missing,
    missing_strategy=missing_strategy,
    missing_threshold=missing_threshold / 100,
    fill_constant=fill_constant,
    drop_missing_identity=drop_missing_identity,
    remove_duplicates=remove_duplicates,
    duplicate_keep=duplicate_keep,
    marks_out_of_range=marks_out_of_range,
    handle_outliers=handle_outliers,
    outlier_action=outlier_action,
)

if preview_clicked:
    try:
        actions = app.controller.preview_cleaning(config)
    except AppError as exc:
        show_error(exc)
    else:
        total = sum(action.affected for action in actions)
        st.markdown(f"#### Preview · {format_int(total)} changes would be made")
        if total:
            show_table(
                pd.DataFrame([action.to_dict() for action in actions]),
                key="cleaning_preview",
            )
        else:
            st.info("These options would not change anything.")

if apply_clicked:
    try:
        with st.spinner("Cleaning the dataset…"):
            report = app.controller.clean(config)
    except AppError as exc:
        show_error(exc)
    else:
        st.success(
            f"Cleaning finished. Quality score {report.score_before:.1f} → "
            f"{report.score_after:.1f}."
        )
        metric_row(
            [
                {"label": "Rows now", "value": format_int(context.row_count)},
                {
                    "label": "Missing cells",
                    "value": format_int(context.quality_after.missing_cells)
                    if context.quality_after
                    else "—",
                },
                {
                    "label": "Duplicate rows",
                    "value": format_int(context.quality_after.duplicate_rows)
                    if context.quality_after
                    else "—",
                },
                {
                    "label": "Score change",
                    "value": f"{report.score_after - report.score_before:+.1f}",
                },
            ]
        )
        st.page_link(
            REPORT,
            label="Open the cleaning report",
            icon=":material/description:",
        )

if context.is_cleaned:
    st.divider()
    st.markdown("#### Undo")
    st.caption(
        "Restore the schema-mapped upload and discard every cleaning step. "
        "The original file on disk is never touched."
    )
    if st.button(
        "Reset to the uploaded data",
        icon=":material/restart_alt:",
        width="stretch",
    ):
        app.controller.reset_working()
        st.rerun()

st.write("")
with st.expander("What each step does"):
    st.markdown(
        "- **Column names** — map headers onto the canonical student schema.\n"
        "- **Text** — trim spaces, collapse doubles and fix name/e-mail casing.\n"
        "- **Types** — parse numbers such as `88%` and mixed date formats.\n"
        "- **Categories** — unify gender, class and section spellings.\n"
        "- **Values** — clear impossible e-mails, ages, marks and future dates.\n"
        "- **Missing** — fill or drop according to the chosen strategy; identity "
        "fields are never invented.\n"
        "- **Duplicates** — drop exact copies and keep the most complete row per "
        "student ID.\n"
        "- **Outliers** — optionally flag or clip statistical outliers."
    )

if current_validation.error_count:
    st.caption(
        f"{format_int(current_validation.error_count)} errors and "
        f"{format_int(current_validation.warning_count)} warnings are currently "
        f"open ({format_pct(current_report.missing_pct)} of cells are missing)."
    )
