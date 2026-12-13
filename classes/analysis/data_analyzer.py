"""Compose the detectors into a single :class:`QualityReport`."""

from __future__ import annotations

import pandas as pd

from classes.analysis.duplicate_detector import DuplicateDetector
from classes.analysis.missing_detector import MissingDetector
from classes.analysis.type_inspector import TypeInspector
from classes.models.quality_report import ColumnProfile, QualityReport
from classes.models.validation_issue import ValidationResult
from utilities.config import CONFIG, AppConfig
from utilities.formatting import truncate
from utilities.value_checks import title_case_name

#: Columns whose values should be in Title Case.
_TITLE_CASE_COLUMNS = frozenset({"full_name", "city"})

#: Columns whose values should be lower-case.
_LOWERCASE_COLUMNS = frozenset({"email"})

#: Canonical gender vocabulary.
_GENDER_VALUES = frozenset({"Male", "Female", "Other"})


class DataAnalyzer:
    """Build the data quality report for a DataFrame.

    The analyzer owns three specialised detectors (composition) and calls them
    in sequence.  It knows nothing about Streamlit, so it can be unit tested
    with plain DataFrames.
    """

    def __init__(self, config: AppConfig = CONFIG) -> None:
        self._config = config
        self._missing = MissingDetector()
        self._duplicates = DuplicateDetector()
        self._types = TypeInspector()

    def analyze(
        self,
        dataframe: pd.DataFrame,
        validation: ValidationResult | None = None,
    ) -> QualityReport:
        """Return a complete quality report for *dataframe*."""
        rows, columns = dataframe.shape
        total_cells = int(rows * columns)

        missing = self._missing.detect(dataframe)
        missing_cells = int(sum(missing.values()))

        duplicates = self._duplicates.detect(dataframe)
        duplicate_rows = duplicates.total_rows

        types = self._types.detect(dataframe)
        consistency_by_column, consistency_issues, text_cells = self._consistency(dataframe)

        invalid_cells = validation.total if validation else 0
        checked_cells = validation.checked_cells if validation else 0

        scores = self._scores(
            total_cells=total_cells,
            missing_cells=missing_cells,
            rows=rows,
            duplicate_rows=duplicate_rows,
            invalid_cells=invalid_cells,
            checked_cells=checked_cells,
            consistency_issues=consistency_issues,
            text_cells=text_cells,
        )
        quality_score = self._weighted_score(scores)

        issues_by_column = validation.by_column() if validation else {}
        profiles = self._profiles(dataframe, types, missing, issues_by_column)

        return QualityReport(
            row_count=int(rows),
            column_count=int(columns),
            total_cells=total_cells,
            missing_cells=missing_cells,
            duplicate_rows=duplicate_rows,
            duplicate_groups=duplicates.groups,
            invalid_cells=invalid_cells,
            checked_cells=checked_cells,
            type_issues=types.total_mismatches,
            consistency_issues=consistency_issues,
            quality_score=quality_score,
            scores=scores,
            profiles=profiles,
            missing_by_column=missing,
            consistency_by_column=consistency_by_column,
        )

    # -- scoring ---------------------------------------------------------
    @staticmethod
    def _scores(
        *,
        total_cells: int,
        missing_cells: int,
        rows: int,
        duplicate_rows: int,
        invalid_cells: int,
        checked_cells: int,
        consistency_issues: int,
        text_cells: int,
    ) -> dict[str, float]:
        """Return the four 0-1 score components."""
        completeness = 1.0 - (missing_cells / total_cells) if total_cells else 1.0
        uniqueness = 1.0 - (duplicate_rows / rows) if rows else 1.0
        validity = 1.0 - (invalid_cells / checked_cells) if checked_cells else 1.0
        consistency = 1.0 - (consistency_issues / text_cells) if text_cells else 1.0
        return {
            "completeness": _clamp(completeness),
            "uniqueness": _clamp(uniqueness),
            "validity": _clamp(validity),
            "consistency": _clamp(consistency),
        }

    def _weighted_score(self, scores: dict[str, float]) -> float:
        """Combine the components using the configured weights."""
        weights = self._config.weights
        total = (
            weights.completeness * scores["completeness"]
            + weights.uniqueness * scores["uniqueness"]
            + weights.validity * scores["validity"]
            + weights.consistency * scores["consistency"]
        )
        return round(total * 100, 1)

    # -- consistency -----------------------------------------------------
    @staticmethod
    def _consistency(dataframe: pd.DataFrame) -> tuple[dict[str, int], int, int]:
        """Count formatting anomalies per column and the number of text cells."""
        by_column: dict[str, int] = {}
        text_cells = 0
        for column in dataframe.columns:
            series = dataframe[column]
            if not (pd.api.types.is_string_dtype(series) or series.dtype == object):
                continue
            values = series.dropna().astype(str)
            if values.empty:
                continue
            text_cells += len(values)
            name = str(column)
            count = int(values.map(lambda value: _is_inconsistent(name, value)).sum())
            if count:
                by_column[name] = count
        return by_column, sum(by_column.values()), text_cells

    # -- profiles --------------------------------------------------------
    @staticmethod
    def _profiles(
        dataframe: pd.DataFrame,
        types,
        missing: dict[str, int],
        issues_by_column: dict[str, int],
    ) -> list[ColumnProfile]:
        """Build one :class:`ColumnProfile` per column."""
        profiles: list[ColumnProfile] = []
        rows = len(dataframe)
        for column in dataframe.columns:
            name = str(column)
            series = dataframe[column]
            missing_count = int(missing.get(name, 0))
            non_null = max(rows - missing_count, 0)
            sample = ""
            non_empty = series.dropna()
            if not non_empty.empty:
                sample = truncate(non_empty.iloc[0], 32)
            profiles.append(
                ColumnProfile(
                    name=name,
                    dtype=types.detected.get(name, "text"),
                    expected_dtype=types.expected.get(name, ""),
                    non_null=non_null,
                    missing=missing_count,
                    missing_pct=(missing_count / rows) if rows else 0.0,
                    unique=int(series.nunique(dropna=True)),
                    invalid=int(issues_by_column.get(name, 0)),
                    sample=sample,
                )
            )
        return profiles


def _clamp(value: float) -> float:
    """Clamp a score to the 0-1 range."""
    return max(0.0, min(1.0, float(value)))


def _is_inconsistent(column: str, value: str) -> bool:
    """Return ``True`` when a text value breaks the column's formatting rule."""
    if value != value.strip() or "  " in value or "\u00a0" in value:
        return True
    if column in _TITLE_CASE_COLUMNS and value != title_case_name(value):
        return True
    if column in _LOWERCASE_COLUMNS and value != value.lower():
        return True
    if column == "gender" and value not in _GENDER_VALUES:
        return True
    if column == "section" and value != value.strip().upper():
        return True
    return False
