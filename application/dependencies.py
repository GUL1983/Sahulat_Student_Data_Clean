"""Build the per-session application object exactly once."""

from __future__ import annotations

import streamlit as st

from classes.student_data_app import StudentDataApp

_APP_KEY = "sahulat_app"


def get_app() -> StudentDataApp:
    """Return the :class:`StudentDataApp` bound to the current session.

    The object is stored in ``st.session_state`` so the loaded dataset and the
    cleaning results survive reruns and page switches.
    """
    if _APP_KEY not in st.session_state:
        st.session_state[_APP_KEY] = StudentDataApp(st.session_state)
    return st.session_state[_APP_KEY]
