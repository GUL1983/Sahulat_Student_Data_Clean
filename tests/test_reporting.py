"""Tests for comparison value objects, report rendering and session state."""

from __future__ import annotations

import json

import pandas as pd
import pytest

from classes.models.cleaning_action import CleaningAction
from classes.models.cleaning_report import CleaningReport
from classes.models.comparison import ColumnDelta, ComparisonResult
from classes.models.dataset_context import DatasetContext
from classes.reporting.data_comparer import DataComparer
from classes.reporting.report_generator import ReportGenerator
from utilities.constants import STAGE_ANALYZED, STAGE_CLEANED, STAGE_EMPTY, STAGE_LOADED
from utilities.state import AppState


def _comparison() -> ComparisonResult:
    return ComparisonResult(
        rows_before=10,
        rows_after=9,
        columns_before=3,
        columns_after=3,
        missing_before=5,
        missing_after=1,
        duplicates_before=1,
        duplicates_after=0,
        invalid_before=4,
        invalid_after=0,
        score_before=80.0,
        score_after=95.0,
        column_deltas=[
            ColumnDelta("email", missing_before=2, missing_after=1,
                        invalid_before=4, invalid_after=0)
        ],
    )


def _report() -> CleaningReport:
    return CleaningReport(
        dataset_name="students.csv",
        actions=[
            CleaningAction("text", "Clean text values", 3, "cells", "trimmed"),
            CleaningAction("duplicates", "Remove duplicate records", 1, "rows"),
        ],
        comparison=_comparison(),
        config_summary={"Trim whitespace": "Yes"},
        notes=["One invalid e-mail remains."],
    )


def test_comparison_summary_and_deltas() -> None:
    comparison = _comparison()
    assert comparison.rows_delta == -1
    assert comparison.missing_delta == -4
    assert comparison.score_delta == pytest.approx(15.0)
    assert comparison.improved is True
    summary = comparison.summary_frame()
    assert set(summary["Metric"]) >= {"Rows", "Missing cells", "Quality score"}
    assert comparison.column_frame().iloc[0]["Column"] == "email"


def test_data_comparer_builds_result(dirty_frame: pd.DataFrame) -> None:
    from classes.analysis.data_analyzer import DataAnalyzer

    analyzer = DataAnalyzer()
    before = analyzer.analyze(dirty_frame)
    after = analyzer.analyze(dirty_frame.drop_duplicates())
    result = DataComparer().compare(before, after)
    assert result.rows_after <= result.rows_before
    assert result.score_after >= 0
    assert result.column_deltas


def test_cleaning_report_properties() -> None:
    report = _report()
    assert report.total_changes == 4
    assert len(report.executed) == 2
    assert report.score_before == 80.0
    assert report.score_after == 95.0
    assert report.duration_seconds >= 0.0
    assert not report.actions_frame().empty
    assert not report.config_frame().empty


def test_report_generator_markdown() -> None:
    markdown = ReportGenerator().to_markdown(_report())
    assert markdown.startswith("# Sahulat cleaning report")
    assert "students.csv" in markdown
    assert "Cleaning steps" in markdown
    assert "One invalid e-mail remains." in markdown


def test_report_generator_html() -> None:
    html = ReportGenerator().to_html(_report())
    assert "<!DOCTYPE html>" in html
    assert "Sahulat cleaning report" in html
    assert "students.csv" in html


def test_report_generator_json() -> None:
    payload = json.loads(ReportGenerator().to_json(_report()))
    assert payload["dataset"] == "students.csv"
    assert payload["comparison"]["score"] == [80.0, 95.0]
    assert len(payload["actions"]) == 2


def test_dataset_context_returns_defensive_copies(dirty_frame: pd.DataFrame) -> None:
    context = DatasetContext(dirty_frame, dirty_frame, source_name="students.csv")
    copy = context.working_df
    copy.loc[0, "full_name"] = "Tampered"

    assert context.working_df.loc[0, "full_name"] != "Tampered"
    assert context.original_df.loc[0, "full_name"] == dirty_frame.loc[0, "full_name"]


def test_dataset_context_reset_restores_baseline(dirty_frame: pd.DataFrame) -> None:
    context = DatasetContext(dirty_frame, dirty_frame, source_name="students.csv")
    context.set_working(dirty_frame.head(1))
    assert context.row_count == 1

    context.reset_working()
    assert context.row_count == len(dirty_frame)
    assert context.is_cleaned is False
    assert context.cleaning_report is None


def test_app_state_stage_progression(dirty_frame: pd.DataFrame) -> None:
    state = AppState({})
    assert state.stage == STAGE_EMPTY

    context = DatasetContext(dirty_frame, dirty_frame, source_name="students.csv")
    state.context = context
    assert state.stage == STAGE_LOADED

    context.quality_before = object()  # type: ignore[assignment]
    assert state.stage == STAGE_ANALYZED

    context.mark_cleaned(_report())
    assert state.stage == STAGE_CLEANED

    state.reset()
    assert state.context is None
    assert state.stage == STAGE_EMPTY


def test_app_state_flash_message_is_one_shot() -> None:
    state = AppState({})
    state.message = "Done"
    assert state.message == "Done"
    assert state.message is None
