"""Presentation helpers that are Streamlit specific but contain no logic."""

from __future__ import annotations

from pathlib import Path

import streamlit as st

_ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets"
_STYLE_FILE = _ASSETS_DIR / "styles" / "main.css"
_LOGO_FILE = _ASSETS_DIR / "logo.svg"


def asset_path(*parts: str) -> str:
    """Return an absolute path inside the ``assets`` folder."""
    return str(_ASSETS_DIR.joinpath(*parts))


def inject_styles() -> None:
    """Inject the small custom stylesheet used by the hero header.

    Everything else (colours, fonts, radii) is configured natively in
    ``.streamlit/config.toml``.  This file only styles the branded hero block.
    """
    if not _STYLE_FILE.exists():
        return
    css = _STYLE_FILE.read_text(encoding="utf-8")
    st.html(f"<style>{css}</style>")


def render_logo() -> None:
    """Render the app logo at the top of the sidebar."""
    if _LOGO_FILE.exists():
        st.logo(str(_LOGO_FILE), size="large")


def hero(title: str, subtitle: str, eyebrow: str | None = None) -> None:
    """Render the branded hero header used on the dashboard."""
    with st.container(key="sahulat_hero"):
        if eyebrow:
            st.caption(eyebrow)
        st.markdown(f"### {title}")
        st.caption(subtitle)
