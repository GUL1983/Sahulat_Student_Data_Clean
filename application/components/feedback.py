"""Empty states and error helpers."""

from __future__ import annotations

import streamlit as st

from classes.student_data_app import StudentDataApp


def empty_state(
    title: str,
    message: str,
    page: str,
    label: str,
    icon: str = "📄",
) -> None:
    """Render a friendly placeholder with a link to the page that fixes it."""
    with st.container(border=True):
        st.markdown(f"### {icon} {title}")
        st.write(message)
        st.page_link(page, label=label, icon=":material/arrow_forward:")


def require_dataset(
    app: StudentDataApp,
    *,
    title: str = "No dataset loaded yet",
    message: str = "Upload a CSV or Excel file to unlock this page.",
) -> bool:
    """Return ``True`` when a dataset is loaded, otherwise render a CTA."""
    if app.has_data:
        return True

    from application.navigation import UPLOAD

    empty_state(title, message, UPLOAD, "Upload a dataset")
    return False


def show_error(exc: Exception) -> None:
    """Render an exception as a readable error box."""
    st.error(str(exc), icon="⚠️")
