"""Metric and score cards."""

from __future__ import annotations

from typing import Any

import streamlit as st

from classes.models.quality_report import QualityReport


def metric_row(items: list[dict[str, Any]], columns: int = 4) -> None:
    """Render a row of bordered metrics.

    Each item is ``{"label": str, "value": str, "delta": str | None,
    "help": str | None}``.
    """
    if not items:
        return
    cols = st.columns(min(columns, len(items)))
    for index, item in enumerate(items):
        with cols[index % len(cols)]:
            st.metric(
                item["label"],
                item["value"],
                delta=item.get("delta"),
                delta_color=item.get("delta_color", "normal"),
                help=item.get("help"),
                border=True,
            )


def score_badge(report: QualityReport) -> None:
    """Render the headline quality score with its grade and weights."""
    with st.container(border=True):
        left, right = st.columns([1, 2])
        with left:
            st.metric(
                "Quality score",
                f"{report.quality_score:.1f} / 100",
                delta=report.grade,
                delta_color="off",
                border=False,
            )
        with right:
            st.caption(
                "Weighted mix of completeness (40%), uniqueness (20%), "
                "validity (25%) and consistency (15%)."
            )
            st.progress(
                min(max(report.quality_score / 100, 0.0), 1.0),
                text=f"{report.grade} · {report.quality_score:.1f}%",
            )
