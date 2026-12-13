"""Browse the original upload and the current working data."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from application.components.cards import metric_row
from application.components.feedback import require_dataset
from application.components.tables import download_table, show_table
from application.dependencies import get_app
from utilities.formatting import format_int

app = get_app()

st.subheader("Data preview")
st.caption(
    "Compare the untouched upload with the current working data. Filters only "
    "affect what you see here; they never change the dataset."
)

if not require_dataset(app):
    st.stop()

context = app.context


def render_frame(dataframe: pd.DataFrame, key: str) -> None:
    """Render one dataset with search, a row limit and a CSV download."""
    if dataframe.empty:
        st.info("This table has no rows.")
        return

    search_col, limit_col = st.columns([2, 1])
    query = search_col.text_input(
        "Search",
        placeholder="Student name, ID or e-mail…",
        key=f"{key}_search",
    )
    maximum = max(1, min(len(dataframe), 1000))
    default = min(100, maximum)
    limit = limit_col.slider(
        "Rows to show",
        min_value=1,
        max_value=maximum,
        value=default,
        step=1,
        key=f"{key}_limit",
    )

    view = dataframe
    if query:
        searchable = [
            column
            for column in ("student_id", "full_name", "email")
            if column in dataframe.columns
        ] or list(dataframe.columns)
        mask = pd.Series(False, index=dataframe.index)
        for column in searchable:
            mask = mask | dataframe[column].astype("string").str.contains(
                query, case=False, na=False, regex=False
            )
        view = dataframe[mask]

    st.caption(
        f"{format_int(len(view))} matching rows · showing up to {limit} · "
        f"{dataframe.shape[1]} columns"
    )
    show_table(view.head(limit), height=420, key=f"{key}_table")

    if not view.empty:
        download_table(
            view,
            file_name=f"{key}_preview.csv",
            label="Download these rows as CSV",
            key=f"{key}_download",
        )


tabs = st.tabs(["Working data", "Original upload"])

with tabs[0]:
    report, _ = app.controller.analyze()
    metric_row(
        [
            {"label": "Rows", "value": format_int(context.row_count)},
            {"label": "Columns", "value": format_int(context.column_count)},
            {"label": "Missing cells", "value": format_int(report.missing_cells)},
            {"label": "Cleaned", "value": "Yes" if context.is_cleaned else "Not yet"},
        ]
    )
    st.write("")
    render_frame(context.working_df, "working")

with tabs[1]:
    original = context.original_df
    st.caption(
        "The original file exactly as uploaded, with its raw headers. This table "
        "is read-only and is never modified by the cleaning steps."
    )
    render_frame(original, "original")
