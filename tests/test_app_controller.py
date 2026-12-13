"""End-to-end tests of the framework-free application controller."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from classes.app_controller import AppController
from classes.models.cleaning_config import CleaningConfig
from classes.student_data_app import StudentDataApp
from utilities.exceptions import EmptyDatasetError, UnsupportedFormatError


def test_controller_requires_a_dataset(controller: AppController) -> None:
    with pytest.raises(EmptyDatasetError):
        controller.analyze()
    with pytest.raises(EmptyDatasetError):
        controller.clean(CleaningConfig())
    with pytest.raises(EmptyDatasetError):
        controller.export("csv")


def test_load_dataset_rejects_unsupported_format(controller: AppController) -> None:
    with pytest.raises(UnsupportedFormatError):
        controller.load_dataset("students.pdf", b"%PDF-1.4")


def test_load_dataset_rejects_empty_file(controller: AppController) -> None:
    with pytest.raises(EmptyDatasetError):
        controller.load_dataset("students.csv", b"")


def test_load_dataset_rejects_missing_identity_columns(
    controller: AppController,
) -> None:
    with pytest.raises(Exception):
        controller.load_dataset("notes.csv", b"Notes\nhello\nworld\n")


@pytest.mark.integration
def test_full_pipeline_on_sample_dataset(
    controller: AppController, sample_csv_path: Path
) -> None:
    context = controller.load_sample(sample_csv_path)
    assert context.source_name == sample_csv_path.name
    assert context.row_count > 300
    assert context.column_count == 12
    assert not context.unmapped_columns

    # The pristine upload must survive every later step untouched.
    original_snapshot = context.original_df.copy(deep=True)

    before_report, before_validation = controller.analyze()
    assert 0.0 <= before_report.quality_score <= 100.0
    assert before_validation.total > 0
    assert before_report.duplicate_rows > 0

    previews = controller.preview_cleaning(CleaningConfig())
    assert len(previews) == 8
    assert context.is_cleaned is False

    report = controller.clean(CleaningConfig())
    assert report.comparison is not None
    assert context.is_cleaned is True
    assert report.score_after >= report.score_before
    assert report.actions_frame().shape[0] == 8

    after_report, after_validation = controller.analyze()
    assert after_report.duplicate_rows <= before_report.duplicate_rows
    assert after_report.duplicate_rows == 0
    assert after_report.missing_cells <= before_report.missing_cells
    assert after_validation.error_count <= before_validation.error_count

    # Rows may only be removed, never invented.
    assert context.row_count <= len(original_snapshot)
    pd.testing.assert_frame_equal(context.original_df, original_snapshot)

    # A flash message is queued for the UI (reading it consumes it).
    message = controller.state.message
    assert message
    assert "quality score" in message


@pytest.mark.integration
def test_exports_and_reports(
    controller: AppController, sample_csv_path: Path
) -> None:
    controller.load_sample(sample_csv_path)
    controller.analyze()
    controller.clean(CleaningConfig())

    csv_payload = controller.export("csv", include_report=True)
    assert csv_payload.file_name.endswith("_cleaned.csv")
    assert csv_payload.data.startswith(b"\xef\xbb\xbf")

    xlsx_payload = controller.export("xlsx", include_report=True)
    assert xlsx_payload.file_name.endswith("_cleaned.xlsx")
    assert xlsx_payload.data[:2] == b"PK"
    assert xlsx_payload.size > 5000

    markdown = controller.report_markdown()
    assert markdown.startswith("# Sahulat cleaning report")
    assert "students_dirty" in markdown

    html = controller.report_html()
    assert "<html" in html

    json_text = controller.report_json()
    assert '"dataset"' in json_text


@pytest.mark.integration
def test_reset_working_restores_the_baseline(
    controller: AppController, sample_csv_path: Path
) -> None:
    context = controller.load_sample(sample_csv_path)
    baseline_rows = len(context.raw_df)

    controller.clean(CleaningConfig())
    assert context.is_cleaned is True
    assert context.row_count <= baseline_rows

    controller.reset_working()
    assert context.is_cleaned is False
    assert context.cleaning_report is None
    assert context.row_count == baseline_rows


@pytest.mark.integration
def test_manual_schema_override(controller: AppController) -> None:
    raw = b"student_id,Who,Where\nS001,Ali,Karachi\nS002,Sara,Lahore\n"
    context = controller.load_dataset(
        "students.csv",
        raw,
    )
    assert "Who" in context.unmapped_columns
    assert "Where" in context.unmapped_columns

    context = controller.apply_schema({"Who": "full_name", "Where": "city"})
    assert "student_id" in context.working_df.columns
    assert "full_name" in context.working_df.columns
    assert context.unmapped_columns == []


def test_session_facade_shares_state() -> None:
    session: dict = {}
    first = StudentDataApp(session)
    assert first.has_data is False
    assert first.stage_is_empty is True

    second = StudentDataApp(session)
    assert second.controller is not first.controller
    # Both facades read the same underlying session dictionary.
    first.state.message = "hello"
    assert second.state.message == "hello"
