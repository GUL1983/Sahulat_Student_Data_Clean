"""Tests for the quality analyzer and its detectors."""

from __future__ import annotations

import pandas as pd
import pytest

from classes.analysis.data_analyzer import DataAnalyzer
from classes.analysis.duplicate_detector import DuplicateDetector
from classes.analysis.missing_detector import MissingDetector
from classes.models.quality_report import QualityReport


def _report(score: float, **overrides: object) -> QualityReport:
    """Build a minimal QualityReport for grade/threshold tests."""
    values = {
        "row_count": 10,
        "column_count": 2,
        "total_cells": 20,
        "missing_cells": 0,
        "duplicate_rows": 0,
        "duplicate_groups": 0,
        "invalid_cells": 0,
        "checked_cells": 20,
        "type_issues": 0,
        "consistency_issues": 0,
        "quality_score": score,
    }
    values.update(overrides)
    return QualityReport(**values)  # type: ignore[arg-type]


def test_analyzer_builds_complete_report(dirty_frame: pd.DataFrame) -> None:
    report = DataAnalyzer().analyze(dirty_frame)

    assert report.row_count == len(dirty_frame)
    assert report.column_count == dirty_frame.shape[1]
    assert report.total_cells == dirty_frame.size
    assert report.missing_cells > 0
    assert report.duplicate_rows >= 1
    assert len(report.profiles) == dirty_frame.shape[1]
    assert 0.0 <= report.quality_score <= 100.0
    assert report.grade in {"Excellent", "Good", "Needs work", "Poor"}
    assert report.has_issues


def test_analyzer_handles_empty_dataframe() -> None:
    report = DataAnalyzer().analyze(pd.DataFrame())
    assert report.row_count == 0
    assert report.column_count == 0
    assert report.quality_score == 100.0
    assert report.profiles == []


def test_score_components_are_bounded(dirty_frame: pd.DataFrame) -> None:
    report = DataAnalyzer().analyze(dirty_frame)
    for component in report.scores.values():
        assert 0.0 <= component <= 1.0


@pytest.mark.parametrize(
    ("score", "grade"),
    [(100.0, "Excellent"), (95.0, "Excellent"), (90.0, "Good"),
     (85.0, "Good"), (75.0, "Needs work"), (70.0, "Needs work"), (69.9, "Poor")],
)
def test_grade_thresholds(score: float, grade: str) -> None:
    assert _report(score).grade == grade


def test_top_missing_orders_by_count() -> None:
    report = _report(90.0, missing_by_column={"a": 3, "b": 9, "c": 0})
    frame = report.top_missing(limit=5)
    assert list(frame["Column"]) == ["b", "a"]
    assert list(frame["Missing"]) == [9, 3]


def test_score_frame_has_four_components(dirty_frame: pd.DataFrame) -> None:
    frame = DataAnalyzer().analyze(dirty_frame).score_frame()
    assert list(frame["Component"]) == [
        "Completeness",
        "Uniqueness",
        "Validity",
        "Consistency",
    ]


def test_missing_detector_counts_placeholders() -> None:
    frame = pd.DataFrame({"a": ["x", "", None, "N/A"], "b": [1, 2, 3, 4]})
    counts = MissingDetector().detect(frame)
    assert counts["a"] == 3
    assert counts["b"] == 0


def test_duplicate_detector_reports_exact_and_key_duplicates(
    dirty_frame: pd.DataFrame,
) -> None:
    findings = DuplicateDetector().detect(dirty_frame, fuzzy=True)
    assert findings.exact_rows >= 1
    assert findings.key_rows >= 1
    assert findings.total_rows >= 1
    assert findings.fuzzy_checked is True


def test_duplicate_detector_handles_empty_frame() -> None:
    findings = DuplicateDetector().detect(pd.DataFrame())
    assert findings.total_rows == 0
    assert findings.fuzzy_groups == []


def test_profiles_include_type_and_sample(dirty_frame: pd.DataFrame) -> None:
    report = DataAnalyzer().analyze(dirty_frame)
    profile = next(item for item in report.profiles if item.name == "student_id")
    assert profile.non_null == len(dirty_frame)
    assert profile.unique == 5  # S002 appears twice in the fixture
    assert profile.sample == "S001"
