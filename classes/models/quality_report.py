"""Value objects describing a data quality assessment."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone

import pandas as pd

from utilities.config import ScoreWeights


@dataclass(frozen=True)
class ColumnProfile:
    """Quality summary for one column."""

    name: str
    dtype: str
    expected_dtype: str
    non_null: int
    missing: int
    missing_pct: float
    unique: int
    invalid: int
    sample: str

    @property
    def is_complete(self) -> bool:
        """Return ``True`` when the column has no missing values."""
        return self.missing == 0

    @property
    def has_type_mismatch(self) -> bool:
        """Return ``True`` when the stored type differs from the expected type."""
        return bool(self.expected_dtype) and self.dtype != self.expected_dtype


@dataclass
class QualityReport:
    """Aggregate quality metrics for a dataset."""

    row_count: int
    column_count: int
    total_cells: int
    missing_cells: int
    duplicate_rows: int
    duplicate_groups: int
    invalid_cells: int
    checked_cells: int
    type_issues: int
    consistency_issues: int
    quality_score: float
    scores: dict[str, float] = field(default_factory=dict)
    profiles: list[ColumnProfile] = field(default_factory=list)
    missing_by_column: dict[str, int] = field(default_factory=dict)
    consistency_by_column: dict[str, int] = field(default_factory=dict)
    generated_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    # -- derived metrics -------------------------------------------------
    @property
    def missing_pct(self) -> float:
        """Return the share of missing cells (0-1)."""
        return self.missing_cells / self.total_cells if self.total_cells else 0.0

    @property
    def duplicate_pct(self) -> float:
        """Return the share of duplicate rows (0-1)."""
        return self.duplicate_rows / self.row_count if self.row_count else 0.0

    @property
    def completeness(self) -> float:
        """Return the completeness score (0-1)."""
        return self.scores.get("completeness", 0.0)

    @property
    def uniqueness(self) -> float:
        """Return the uniqueness score (0-1)."""
        return self.scores.get("uniqueness", 0.0)

    @property
    def validity(self) -> float:
        """Return the validity score (0-1)."""
        return self.scores.get("validity", 0.0)

    @property
    def consistency(self) -> float:
        """Return the consistency score (0-1)."""
        return self.scores.get("consistency", 0.0)

    @property
    def grade(self) -> str:
        """Return a short human verdict for the score."""
        if self.quality_score >= 95:
            return "Excellent"
        if self.quality_score >= 85:
            return "Good"
        if self.quality_score >= 70:
            return "Needs work"
        return "Poor"

    @property
    def has_issues(self) -> bool:
        """Return ``True`` when any problem was detected."""
        return bool(
            self.missing_cells
            or self.duplicate_rows
            or self.invalid_cells
            or self.type_issues
        )

    # -- presentation ----------------------------------------------------
    def to_frame(self) -> pd.DataFrame:
        """Return the per-column profiles as a display DataFrame."""
        rows = [
            {
                "Column": profile.name,
                "Detected type": profile.dtype,
                "Expected type": profile.expected_dtype,
                "Missing": profile.missing,
                "Missing %": round(profile.missing_pct * 100, 1),
                "Unique": profile.unique,
                "Invalid": profile.invalid,
                "Sample value": profile.sample,
            }
            for profile in self.profiles
        ]
        return pd.DataFrame(rows)

    def top_missing(self, limit: int = 10) -> pd.DataFrame:
        """Return the columns with the most missing values."""
        items = sorted(self.missing_by_column.items(), key=lambda item: item[1], reverse=True)
        items = [(name, count) for name, count in items if count > 0][:limit]
        return pd.DataFrame(items, columns=["Column", "Missing"])

    def score_frame(self) -> pd.DataFrame:
        """Return the weighted score components as a DataFrame."""
        return pd.DataFrame(
            [
                {"Component": "Completeness", "Score": round(self.completeness * 100, 1)},
                {"Component": "Uniqueness", "Score": round(self.uniqueness * 100, 1)},
                {"Component": "Validity", "Score": round(self.validity * 100, 1)},
                {"Component": "Consistency", "Score": round(self.consistency * 100, 1)},
            ]
        )

    @staticmethod
    def weights() -> ScoreWeights:
        """Return the score weights used to build the report."""
        return ScoreWeights()
