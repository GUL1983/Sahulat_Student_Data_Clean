"""Tests for the individual cleaners and the composite pipeline."""

from __future__ import annotations

from classes.cleaning.base_cleaner import BaseCleaner
from classes.cleaning.cleaners.column_name_cleaner import ColumnNameCleaner
from classes.cleaning.cleaners.duplicate_cleaner import DuplicateCleaner
from classes.cleaning.cleaners.missing_value_cleaner import MissingValueCleaner
from classes.cleaning.cleaners.text_cleaner import TextCleaner
from classes.cleaning.cleaning_pipeline import CleaningPipeline
from classes.models.cleaning_config import MISSING_STRATEGIES, CleaningConfig

import pandas as pd
import pytest


def _apply(
    cleaner: BaseCleaner,
    frame: pd.DataFrame,
    config: CleaningConfig | None = None,
) -> tuple[pd.DataFrame, object]:
    """Run a cleaner and return ``(dataframe, action)`` for assertions."""
    result = cleaner.clean(frame, config or CleaningConfig())
    return result.dataframe, result.action


def test_column_name_cleaner_maps_and_snake_cases() -> None:
    frame = pd.DataFrame({" Student ID ": ["S001"], "Random Header": ["x"]})
    cleaned, action = _apply(ColumnNameCleaner(), frame)
    assert list(cleaned.columns) == ["student_id", "random_header"]
    assert action.affected == 2


def test_column_name_cleaner_can_be_disabled() -> None:
    frame = pd.DataFrame({" Student ID ": ["S001"]})
    cleaned, action = _apply(
        ColumnNameCleaner(), frame, CleaningConfig(standardize_columns=False)
    )
    assert list(cleaned.columns) == [" Student ID "]
    assert action.affected == 0


def test_text_cleaner_trims_and_recases() -> None:
    frame = pd.DataFrame(
        {
            "full_name": ["  ayesha   khan "],
            "email": ["AYESHA@Example.com"],
            "city": [" karachi "],
        }
    )
    cleaned, action = _apply(TextCleaner(), frame)
    assert cleaned.loc[0, "full_name"] == "Ayesha Khan"
    assert cleaned.loc[0, "email"] == "ayesha@example.com"
    assert cleaned.loc[0, "city"] == "Karachi"
    assert action.affected >= 3


def test_duplicate_cleaner_removes_exact_copies() -> None:
    frame = pd.DataFrame(
        {
            "student_id": ["S001", "S001", "S001"],
            "full_name": ["Ali", "Ali", "Ali"],
        }
    )
    cleaned, action = _apply(DuplicateCleaner(), frame)
    assert len(cleaned) == 1
    assert action.affected == 2


def test_duplicate_cleaner_keeps_most_complete_key_row() -> None:
    frame = pd.DataFrame(
        {
            "student_id": ["S001", "S001"],
            "full_name": ["Ali", "Ali"],
            "email": [None, "ali@example.com"],
        }
    )
    cleaned, action = _apply(DuplicateCleaner(), frame)
    assert len(cleaned) == 1
    assert cleaned.iloc[0]["email"] == "ali@example.com"
    assert action.affected == 1


def test_duplicate_cleaner_can_be_disabled() -> None:
    frame = pd.DataFrame({"student_id": ["S001", "S001"]})
    cleaned, action = _apply(
        DuplicateCleaner(), frame, CleaningConfig(remove_duplicates=False)
    )
    assert len(cleaned) == 2
    assert action.affected == 0


def test_missing_cleaner_drop_rows() -> None:
    frame = pd.DataFrame(
        {
            "student_id": ["S001", "S002"],
            "full_name": ["Ali", "Sara"],
            "city": ["Lahore", None],
        }
    )
    cleaned, action = _apply(
        MissingValueCleaner(),
        frame,
        CleaningConfig(missing_strategy="drop_rows", drop_missing_identity=False),
    )
    assert len(cleaned) == 1
    assert action.affected >= 1


def test_missing_cleaner_never_fills_identity_fields() -> None:
    frame = pd.DataFrame(
        {
            "student_id": ["S001", "S002"],
            "full_name": ["Ali", None],
            "email": ["ali@example.com", None],
            "city": ["Lahore", None],
        }
    )
    cleaned, _ = _apply(
        MissingValueCleaner(), frame, CleaningConfig(drop_missing_identity=False)
    )
    assert pd.isna(cleaned.loc[1, "email"])
    assert pd.isna(cleaned.loc[1, "full_name"])
    # Non-identity text columns are filled with the constant.
    assert cleaned.loc[1, "city"] == "Unknown"


def test_missing_cleaner_drops_rows_without_identity() -> None:
    frame = pd.DataFrame(
        {
            "student_id": ["S001", None],
            "full_name": ["Ali", "Sara"],
            "city": ["Lahore", "Multan"],
        }
    )
    cleaned, action = _apply(
        MissingValueCleaner(), frame, CleaningConfig(drop_missing_identity=True)
    )
    assert len(cleaned) == 1
    assert action.affected == 1


def test_pipeline_default_has_eight_steps() -> None:
    pipeline = CleaningPipeline.build_default()
    assert len(pipeline.cleaners) == 8


def test_pipeline_is_non_destructive(dirty_frame: pd.DataFrame) -> None:
    snapshot = dirty_frame.copy(deep=True)
    pipeline = CleaningPipeline.build_default()
    pipeline.run(dirty_frame, CleaningConfig())
    pd.testing.assert_frame_equal(dirty_frame, snapshot)


def test_pipeline_cleans_dirty_data(dirty_frame: pd.DataFrame) -> None:
    pipeline = CleaningPipeline.build_default()
    cleaned, actions = pipeline.run(dirty_frame, CleaningConfig())

    assert len(actions) == 8
    assert 0 < len(cleaned) <= len(dirty_frame)
    assert cleaned["student_id"].notna().all()
    assert cleaned["full_name"].notna().all()
    assert cleaned["email"].isna().sum() >= 1  # the invalid address was cleared


def test_pipeline_dry_run_matches_without_mutating(dirty_frame: pd.DataFrame) -> None:
    snapshot = dirty_frame.copy(deep=True)
    pipeline = CleaningPipeline.build_default()

    previews = pipeline.dry_run(dirty_frame, CleaningConfig())
    actual, _ = pipeline.run(dirty_frame, CleaningConfig())

    assert len(previews) == len(pipeline.cleaners)
    assert all(action.preview for action in previews)
    pd.testing.assert_frame_equal(dirty_frame, snapshot)
    assert len(actual) < len(dirty_frame)


def test_pipeline_respects_disabled_steps(dirty_frame: pd.DataFrame) -> None:
    pipeline = CleaningPipeline.build_default()
    config = CleaningConfig(
        standardize_columns=False,
        trim_whitespace=False,
        standardize_case=False,
        coerce_types=False,
        normalize_categories=False,
        correct_values=False,
        fill_missing=False,
        remove_duplicates=False,
    )
    cleaned, actions = pipeline.run(dirty_frame, config)
    pd.testing.assert_frame_equal(cleaned.reset_index(drop=True), dirty_frame)
    assert all(action.affected == 0 for action in actions)


def test_missing_strategies_are_documented() -> None:
    assert "auto" in MISSING_STRATEGIES
    assert "drop_rows" in MISSING_STRATEGIES
    labels = CleaningConfig().describe()
    assert labels["Handle missing values"] == "Yes"
    assert "Missing-value strategy" in labels


@pytest.mark.parametrize("strategy", ["auto", "fill_median", "fill_mode", "fill_constant"])
def test_each_fill_strategy_runs(dirty_frame: pd.DataFrame, strategy: str) -> None:
    pipeline = CleaningPipeline.build_default()
    cleaned, _ = pipeline.run(
        dirty_frame,
        CleaningConfig(missing_strategy=strategy, drop_missing_identity=True),
    )
    assert not cleaned.empty
