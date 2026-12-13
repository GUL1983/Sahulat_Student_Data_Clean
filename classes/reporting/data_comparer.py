"""Compare two quality reports (before and after cleaning)."""

from __future__ import annotations

from classes.models.comparison import ColumnDelta, ComparisonResult
from classes.models.quality_report import QualityReport


class DataComparer:
    """Build a :class:`ComparisonResult` from two quality reports."""

    def compare(
        self, before: QualityReport, after: QualityReport
    ) -> ComparisonResult:
        """Return the differences between *before* and *after*."""
        before_profiles = {profile.name: profile for profile in before.profiles}
        after_profiles = {profile.name: profile for profile in after.profiles}

        deltas: list[ColumnDelta] = []
        for name, profile in before_profiles.items():
            updated = after_profiles.get(name)
            deltas.append(
                ColumnDelta(
                    column=name,
                    missing_before=profile.missing,
                    missing_after=updated.missing if updated else 0,
                    invalid_before=profile.invalid,
                    invalid_after=updated.invalid if updated else 0,
                )
            )
        for name, profile in after_profiles.items():
            if name in before_profiles:
                continue
            deltas.append(
                ColumnDelta(
                    column=name,
                    missing_before=0,
                    missing_after=profile.missing,
                    invalid_before=0,
                    invalid_after=profile.invalid,
                )
            )

        return ComparisonResult(
            rows_before=before.row_count,
            rows_after=after.row_count,
            columns_before=before.column_count,
            columns_after=after.column_count,
            missing_before=before.missing_cells,
            missing_after=after.missing_cells,
            duplicates_before=before.duplicate_rows,
            duplicates_after=after.duplicate_rows,
            invalid_before=before.invalid_cells,
            invalid_after=after.invalid_cells,
            score_before=before.quality_score,
            score_after=after.quality_score,
            column_deltas=deltas,
        )
