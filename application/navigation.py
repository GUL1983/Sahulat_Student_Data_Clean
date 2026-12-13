"""Sidebar navigation for the seven application pages."""

from __future__ import annotations

import streamlit as st

#: Page paths, relative to ``app.py``.  Shared with the page-link helpers.
DASHBOARD = "application/app_pages/dashboard.py"
UPLOAD = "application/app_pages/upload.py"
PREVIEW = "application/app_pages/preview.py"
QUALITY = "application/app_pages/quality.py"
CLEANING = "application/app_pages/cleaning.py"
REPORT = "application/app_pages/report.py"
EXPORT = "application/app_pages/export.py"


def build_navigation() -> st.Page:
    """Create and return the active page for this rerun."""
    return st.navigation(
        {
            "Workspace": [
                st.Page(
                    DASHBOARD,
                    title="Dashboard",
                    icon=":material/dashboard:",
                    help=(
                        "Health overview of the loaded dataset: quality score, "
                        "missing values, duplicates and the next recommended step."
                    ),
                ),
                st.Page(
                    UPLOAD,
                    title="Upload data",
                    icon=":material/upload_file:",
                    help=(
                        "Upload a CSV or Excel file, pick a worksheet, and review "
                        "how the source columns map onto the student schema."
                    ),
                ),
                st.Page(
                    PREVIEW,
                    title="Data preview",
                    icon=":material/table_view:",
                    help=(
                        "Browse the original upload and the current working data, "
                        "search for a student, and download the visible rows."
                    ),
                ),
                st.Page(
                    QUALITY,
                    title="Quality analysis",
                    icon=":material/fact_check:",
                    help=(
                        "Inspect column profiles, validation issues and possible "
                        "duplicate students before deciding what to clean."
                    ),
                ),
            ],
            "Cleaning": [
                st.Page(
                    CLEANING,
                    title="Clean data",
                    icon=":material/cleaning_services:",
                    help=(
                        "Choose the cleaning steps, preview their impact, then apply "
                        "them to a copy of the dataset. The upload is never changed."
                    ),
                ),
                st.Page(
                    REPORT,
                    title="Cleaning report",
                    icon=":material/description:",
                    help=(
                        "Compare the data before and after cleaning, review every "
                        "action, and download the report as Markdown, HTML or JSON."
                    ),
                ),
                st.Page(
                    EXPORT,
                    title="Export dataset",
                    icon=":material/download:",
                    help=(
                        "Download the cleaned data as a formatted Excel workbook or "
                        "a UTF-8 CSV, optionally including the cleaning report."
                    ),
                ),
            ],
        },
        position="sidebar",
    )
