"""ECharts helpers used by the dashboard, quality and report pages."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from classes.models.comparison import ComparisonResult
from classes.models.quality_report import QualityReport
from classes.models.validation_issue import ValidationResult

INDIGO = "#4F46E5"
AMBER = "#F59E0B"
RED = "#EF4444"
SLATE = "#94A3B8"

_GRID = {"left": 8, "right": 48, "top": 12, "bottom": 8, "containLabel": True}


def score_components_chart(report: QualityReport) -> None:
    """Show the four weighted quality components as a horizontal bar chart."""
    dataframe = report.score_frame()
    st.echarts_chart(
        {
            "tooltip": {"trigger": "axis"},
            "grid": _GRID,
            "xAxis": {
                "type": "value",
                "max": 100,
                "axisLabel": {"formatter": "{value}%"},
            },
            "yAxis": {"type": "category", "inverse": True},
            "dataset": {"source": dataframe},
            "series": [
                {
                    "type": "bar",
                    "name": "Score",
                    "encode": {"x": "Score", "y": "Component"},
                    "label": {
                        "show": True,
                        "position": "right",
                        "formatter": "{c}%",
                    },
                    "itemStyle": {"color": INDIGO, "borderRadius": [0, 4, 4, 0]},
                }
            ],
        },
        alt=(
            "Horizontal bar chart of the quality score components: "
            + ", ".join(
                f"{row.Component} {row.Score}%" for row in dataframe.itertuples()
            )
        ),
    )


def missing_chart(report: QualityReport, limit: int = 10) -> None:
    """Show the columns with the most missing values."""
    dataframe = report.top_missing(limit)
    if dataframe.empty:
        st.caption("No missing values were found in this dataset.")
        return

    st.echarts_chart(
        {
            "tooltip": {"trigger": "axis"},
            "grid": _GRID,
            "xAxis": {"type": "value"},
            "yAxis": {"type": "category", "inverse": True},
            "dataset": {"source": dataframe},
            "series": [
                {
                    "type": "bar",
                    "name": "Missing cells",
                    "encode": {"x": "Missing", "y": "Column"},
                    "label": {"show": True, "position": "right"},
                    "itemStyle": {"color": AMBER, "borderRadius": [0, 4, 4, 0]},
                }
            ],
        },
        alt="Bar chart of missing cells per column: "
        + ", ".join(
            f"{row.Column} {row.Missing}" for row in dataframe.itertuples()
        ),
    )


def issues_chart(validation: ValidationResult, limit: int = 10) -> None:
    """Show the validation rules that fired most often."""
    dataframe = validation.by_rule().head(limit)
    if dataframe.empty:
        st.caption("No validation issues were found.")
        return

    st.echarts_chart(
        {
            "tooltip": {"trigger": "axis"},
            "grid": _GRID,
            "xAxis": {"type": "value"},
            "yAxis": {"type": "category", "inverse": True},
            "dataset": {"source": dataframe},
            "series": [
                {
                    "type": "bar",
                    "name": "Issues",
                    "encode": {"x": "Issues", "y": "Rule"},
                    "label": {"show": True, "position": "right"},
                    "itemStyle": {"color": RED, "borderRadius": [0, 4, 4, 0]},
                }
            ],
        },
        alt="Bar chart of validation issues per rule: "
        + ", ".join(
            f"{row.Rule} {row.Issues}" for row in dataframe.itertuples()
        ),
    )


def comparison_chart(comparison: ComparisonResult) -> None:
    """Show before/after counts for missing, duplicate and invalid values."""
    dataframe = comparison.summary_frame()
    dataframe = dataframe[
        dataframe["Metric"].isin(["Missing cells", "Duplicate rows", "Invalid values"])
    ]
    if dataframe.empty:
        return

    st.echarts_chart(
        {
            "legend": {},
            "tooltip": {"trigger": "axis"},
            "grid": _GRID,
            "xAxis": {"type": "category"},
            "yAxis": {"type": "value"},
            "dataset": {"source": dataframe},
            "series": [
                {
                    "type": "bar",
                    "name": "Before",
                    "encode": {"x": "Metric", "y": "Before"},
                    "itemStyle": {"color": SLATE, "borderRadius": [4, 4, 0, 0]},
                },
                {
                    "type": "bar",
                    "name": "After",
                    "encode": {"x": "Metric", "y": "After"},
                    "itemStyle": {"color": INDIGO, "borderRadius": [4, 4, 0, 0]},
                },
            ],
        },
        alt="Grouped bar chart comparing missing, duplicate and invalid counts "
        "before and after cleaning.",
    )


def distribution_chart(dataframe: pd.DataFrame, column: str) -> None:
    """Show the value counts of a categorical column as a bar chart."""
    if column not in dataframe.columns:
        return
    counts = (
        dataframe[column]
        .dropna()
        .astype(str)
        .value_counts()
        .head(12)
        .rename_axis("Value")
        .reset_index(name="Students")
    )
    if counts.empty:
        st.caption(f"No values available for {column}.")
        return

    st.echarts_chart(
        {
            "tooltip": {"trigger": "axis"},
            "grid": _GRID,
            "xAxis": {"type": "value"},
            "yAxis": {"type": "category", "inverse": True},
            "dataset": {"source": counts},
            "series": [
                {
                    "type": "bar",
                    "name": "Students",
                    "encode": {"x": "Students", "y": "Value"},
                    "itemStyle": {"color": INDIGO, "borderRadius": [0, 4, 4, 0]},
                }
            ],
        },
        alt=f"Bar chart of the distribution of {column}.",
    )
