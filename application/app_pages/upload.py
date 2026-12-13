"""Upload a file, choose a worksheet and review the schema mapping."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import streamlit as st

from application.components.feedback import show_error
from application.components.tables import show_table
from application.dependencies import get_app
from classes.loaders.loader_factory import LoaderFactory
from classes.models.student_schema import StudentSchema
from utilities.constants import ENCODINGS, SUPPORTED_EXTENSIONS
from utilities.exceptions import AppError
from utilities.file_utils import excel_sheet_names, is_excel_file
from utilities.formatting import format_bytes, format_int

_ROOT = Path(__file__).resolve().parents[2]
_SAMPLE_CSV = _ROOT / "sample_data" / "students_dirty.csv"

app = get_app()
controller = app.controller

st.subheader("Upload data")
st.caption(
    "Supported formats: "
    + ", ".join(extension.lstrip(".") for extension in SUPPORTED_EXTENSIONS)
    + ". The original upload is kept untouched; cleaning happens on a copy."
)

# ---------------------------------------------------------------------------
# Current dataset
# ---------------------------------------------------------------------------
context = app.context
if context is not None:
    with st.container(border=True):
        header_left, header_right = st.columns([3, 1])
        with header_left:
            st.markdown(f"#### {context.source_name}")
            st.caption(
                f"{format_int(context.row_count)} rows · "
                f"{context.column_count} columns · "
                f"{format_bytes(context.source_size)} · "
                f"stage: {app.stage}"
            )
        with header_right:
            if st.button(
                "Remove dataset",
                icon=":material/delete:",
                width="stretch",
                help="Forget the dataset and every cleaning result.",
            ):
                app.reset()
                st.rerun()

        mapping_rows = []
        for raw in context.original_df.columns:
            key = str(raw).strip()
            mapping_rows.append(
                {
                    "Source column": key,
                    "Mapped to": context.schema_map.get(key, "— kept as is —"),
                }
            )
        st.markdown("**Schema mapping**")
        show_table(pd.DataFrame(mapping_rows), height=260)
        if context.unmapped_columns:
            st.warning(
                "These columns were kept as-is because they do not match the "
                "student schema: " + ", ".join(context.unmapped_columns)
            )

        with st.expander("Adjust the column mapping"):
            st.caption(
                "Map a source column onto a schema field when the automatic "
                "match is wrong. Applying a mapping re-reads the original upload."
            )
            options = ["— keep as is —", *StudentSchema.names()]
            source_columns = [str(column).strip() for column in context.original_df.columns]
            with st.form("schema_mapping_form"):
                selects = st.columns(2)
                choices: dict[str, str | None] = {}
                for index, source in enumerate(source_columns):
                    current = context.schema_map.get(source, "— keep as is —")
                    if current not in options:
                        current = "— keep as is —"
                    choice = selects[index % 2].selectbox(
                        source,
                        options,
                        index=options.index(current),
                        key=f"schema_map_{index}",
                    )
                    choices[source] = None if choice == "— keep as is —" else choice

                if st.form_submit_button(
                    "Apply mapping",
                    icon=":material/check:",
                    width="stretch",
                ):
                    try:
                        controller.apply_schema(choices)
                        st.success("Column mapping updated.")
                        st.rerun()
                    except AppError as exc:
                        show_error(exc)

    st.divider()

# ---------------------------------------------------------------------------
# New upload
# ---------------------------------------------------------------------------
st.markdown("#### Upload a new file")
uploaded = st.file_uploader(
    "Student dataset",
    type=[extension.lstrip(".") for extension in SUPPORTED_EXTENSIONS],
    help="CSV, TXT, XLSX or XLSM. The first worksheet is used by default.",
)

if uploaded is not None:
    data = uploaded.getvalue()
    file_name = uploaded.name
    sheet_name: str | None = None
    encoding: str | None = None

    try:
        if is_excel_file(file_name):
            sheet_names = excel_sheet_names(data)
            sheet_name = st.selectbox(
                "Worksheet",
                sheet_names,
                index=0,
                key="upload_sheet_name",
            )
        else:
            encoding = st.selectbox(
                "Text encoding",
                ENCODINGS,
                index=0,
                key="upload_encoding",
                help="'auto' tries UTF-8, Windows-1252 and Latin-1 in order.",
            )

        with st.expander("Preview the first rows", expanded=True):
            loader = LoaderFactory.create(file_name)
            preview = loader.load(
                data,
                file_name=file_name,
                sheet_name=sheet_name,
                encoding=encoding,
            )
            show_table(preview.head(8), height=280)
            st.caption(
                f"{format_int(len(preview))} rows · {preview.shape[1]} columns detected"
            )
    except AppError as exc:
        show_error(exc)
        st.stop()

    if st.button(
        "Load this dataset",
        type="primary",
        icon=":material/publish:",
        width="stretch",
    ):
        try:
            controller.load_dataset(
                file_name,
                data,
                sheet_name=sheet_name,
                encoding=encoding,
            )
            st.success(f"{file_name} is ready for analysis.")
            st.rerun()
        except AppError as exc:
            show_error(exc)

# ---------------------------------------------------------------------------
# Sample dataset
# ---------------------------------------------------------------------------
st.divider()
left, right = st.columns([2, 1])
with left:
    st.markdown("#### No file handy?")
    st.caption(
        "The bundled sample contains 320 students with realistic data-entry "
        "mistakes: duplicates, bad e-mails, impossible ages, mixed dates and "
        "inconsistent categories."
    )
with right:
    if st.button(
        "Load sample dataset",
        icon=":material/science:",
        width="stretch",
        disabled=not _SAMPLE_CSV.exists(),
    ):
        try:
            controller.load_sample(_SAMPLE_CSV)
            st.success("Sample dataset loaded.")
            st.rerun()
        except AppError as exc:
            show_error(exc)
    if not _SAMPLE_CSV.exists():
        st.caption("Run `python -m utilities.sample_data_generator` first.")
