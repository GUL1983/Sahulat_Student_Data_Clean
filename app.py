"""Sahulat — student data cleaning studio.

Run with::

    streamlit run app.py
"""

from __future__ import annotations

import streamlit as st

from application.dependencies import get_app
from application.navigation import build_navigation
from utilities.constants import APP_NAME, APP_SUBTITLE, APP_VERSION
from utilities.exceptions import AppError
from utilities.styling import inject_styles, render_logo

st.set_page_config(
    page_title=f"{APP_NAME} · {APP_SUBTITLE}",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded",
)

inject_styles()
render_logo()

app = get_app()
page = build_navigation()

with st.sidebar:
    st.divider()
    context = app.context
    if context is None:
        st.caption("No dataset loaded yet")
    else:
        st.caption("CURRENT DATASET")
        st.markdown(f"**{context.source_name}**")
        st.caption(
            f"{context.row_count:,} rows · {context.column_count} columns · "
            f"{app.stage}"
        )

    st.divider()
    if st.button(
        "Start over",
        icon=":material/restart_alt:",
        width="stretch",
        help="Remove the loaded dataset and every cleaning result.",
    ):
        app.reset()
        st.rerun()

    st.caption(f"{APP_NAME} v{APP_VERSION}")

flash = app.state.message
if flash:
    st.toast(flash, icon="✅")

try:
    page.run()
except AppError as exc:
    st.error(str(exc), icon="⚠️")
