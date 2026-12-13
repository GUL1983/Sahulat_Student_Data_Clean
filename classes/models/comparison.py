"""Before/after comparison value objects."""

from __future__ import annotations

from dataclasses import dataclass, field

import pandas as pd


@dataclass(frozen=True)
class ColumnDelta:
    """Missing/invalid counts for one column before and after cleaning."""

    column: str
    missing_before: int
    missing_after: int
    invalid_before: int
    invalid_after: int

    @property
    def missing_delta(self) -> int:
        """Return the change in missing values (negative is an improvement)."""
        return self.missing_after - self.missing_before

    @property
    def invalid_delta(self) -> int:
        """Return the change in invalid values."""
        return self.invalid_after - self.invalid_before


@dataclass
class ComparisonResult:
    """Dataset-level metrics before and after a cleaning run."""

    rows_before: int
    rows_after: int
    columns_before: int
    columns_after: int
    missing_before: int
    missing_after: int
    duplicates_before: int
    duplicates_after: int
    invalid_before: int
    invalid_after: int
    score_before: float
    score_after: float
    column_deltas: list[ColumnDelta] = field(default_factory=list)

    # -- deltas ----------------------------------------------------------
    @property
    def rows_delta(self) -> int:
        """Return the change in row count."""
        return self.rows_after - self.rows_before

    @property
    def missing_delta(self) -> int:
        """Return the change in missing cells."""
        return self.missing_after - self.missing_before

    @property
    def duplicate_delta(self) -> int:
        """Return the change in duplicate rows."""
        return self.duplicates_after - self.duplicates_before

    @property
    def invalid_delta(self) -> int:
        """Return the change in invalid cells."""
        return self.invalid_after - self.invalid_before

    @property
    def score_delta(self) -> float:
        """Return the change in the quality score."""
        return self.score_after - self.score_before

    @property
    def improved(self) -> bool:
        """Return ``True`` when the score did not get worse."""
        return self.score_after >= self.score_before

    # -- presentation ----------------------------------------------------
    def summary_frame(self) -> pd.DataFrame:
        """Return the headline comparison as a display DataFrame."""
        return pd.DataFrame(
            [
                {
                    "Metric": "Rows",
                    "Before": self.rows_before,
                    "After": self.rows_after,
                    "Change": self.rows_delta,
                },
                {
                    "Metric": "Columns",
                    "Before": self.columns_before,
                    "After": self.columns_after,
                    "Change": self.columns_after - self.columns_before,
                },
                {
                    "Metric": "Missing cells",
                    "Before": self.missing_before,
                    "After": self.missing_after,
                    "Change": self.missing_delta,
                },
                {
                    "Metric": "Duplicate rows",
                    "Before": self.duplicates_before,
                    "After": self.duplicates_after,
                    "Change": self.duplicate_delta,
                },
                {
                    "Metric": "Invalid values",
                    "Before": self.invalid_before,
                    "After": self.invalid_after,
                    "Change": self.invalid_delta,
                },
                {
                    "Metric": "Quality score",
                    "Before": round(self.score_before, 1),
                    "After": round(self.score_after, 1),
                    "Change": round(self.score_delta, 1),
                },
            ]
        )

    def column_frame(self) -> pd.DataFrame:
        """Return the per-column comparison as a display DataFrame."""
        return pd.DataFrame(
            [
                {
                    "Column": delta.column,
                    "Missing before": delta.missing_before,
                    "Missing after": delta.missing_after,
                    "Missing change": delta.missing_delta,
                    "Invalid before": delta.invalid_before,
                    "Invalid after": delta.invalid_after,
                }
                for delta in self.column_deltas
            ]
        )
