"""The immutable envelope that travels through the cleaning pipeline."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import TYPE_CHECKING, Any

import pandas as pd

if TYPE_CHECKING:  # pragma: no cover - typing only
    from classes.models.cleaning_action import CleaningAction
    from classes.models.cleaning_report import CleaningReport
    from classes.models.quality_report import QualityReport
    from classes.models.validation_issue import ValidationResult


class DatasetContext:
    """Hold the three versions of a dataset and its processing metadata.

    * ``original_df`` - exactly what the user uploaded, never modified.
    * ``raw_df`` - the original after column mapping, the cleaning baseline.
    * ``working_df`` - the current state after cleaning steps.

    Every public DataFrame property returns a defensive copy so no caller can
    accidentally mutate the stored data (encapsulation).
    """

    def __init__(
        self,
        original_df: pd.DataFrame,
        raw_df: pd.DataFrame,
        source_name: str,
        *,
        source_size: int = 0,
        sheet_name: str | None = None,
        schema_map: dict[str, str] | None = None,
        unmapped_columns: list[str] | None = None,
    ) -> None:
        self._original_df = original_df.copy(deep=True)
        self._raw_df = raw_df.copy(deep=True)
        self._working_df = raw_df.copy(deep=True)

        self.source_name = source_name
        self.source_size = source_size
        self.sheet_name = sheet_name
        self.schema_map: dict[str, str] = dict(schema_map or {})
        self.unmapped_columns: list[str] = list(unmapped_columns or [])
        self.loaded_at = datetime.now(timezone.utc)

        # Populated as the user moves through the pipeline.
        self.quality_before: QualityReport | None = None
        self.quality_after: QualityReport | None = None
        self.validation: ValidationResult | None = None
        self.cleaning_report: CleaningReport | None = None
        self.actions: list[CleaningAction] = []
        self.analyzed_at: datetime | None = None
        self.analyzed_signature: tuple[int, int, datetime | None] | None = None
        self.cleaned_at: datetime | None = None

    # -- data access -----------------------------------------------------
    @property
    def original_df(self) -> pd.DataFrame:
        """Return a copy of the untouched uploaded data."""
        return self._original_df.copy(deep=True)

    @property
    def raw_df(self) -> pd.DataFrame:
        """Return a copy of the schema-mapped baseline."""
        return self._raw_df.copy(deep=True)

    @property
    def working_df(self) -> pd.DataFrame:
        """Return a copy of the current working data."""
        return self._working_df.copy(deep=True)

    def set_working(self, dataframe: pd.DataFrame) -> None:
        """Replace the working data with a cleaned copy."""
        self._working_df = dataframe.copy(deep=True)

    def reset_working(self) -> None:
        """Discard every cleaning step and return to the baseline."""
        self._working_df = self._raw_df.copy(deep=True)
        self.actions = []
        self.cleaned_at = None
        self.cleaning_report = None
        self.quality_after = None
        self.analyzed_signature = None

    def mark_cleaned(self, report: "CleaningReport") -> None:
        """Record that a cleaning run finished."""
        self.cleaned_at = datetime.now(timezone.utc)
        self.cleaning_report = report

    # -- convenience -----------------------------------------------------
    @property
    def row_count(self) -> int:
        """Return the number of rows in the working data."""
        return int(len(self._working_df))

    @property
    def column_count(self) -> int:
        """Return the number of columns in the working data."""
        return int(self._working_df.shape[1])

    @property
    def is_cleaned(self) -> bool:
        """Return ``True`` when at least one cleaning run has been applied."""
        return self.cleaned_at is not None

    @property
    def current_report(self) -> "QualityReport | None":
        """Return the report for the current data (after cleaning if present)."""
        if self.is_cleaned and self.quality_after is not None:
            return self.quality_after
        return self.quality_before

    @property
    def source_label(self) -> str:
        """Return a short label describing the source file."""
        if self.sheet_name:
            return f"{self.source_name} · {self.sheet_name}"
        return self.source_name

    def info(self) -> dict[str, Any]:
        """Return a small dictionary used by the dashboard info card."""
        return {
            "File": self.source_name,
            "Sheet": self.sheet_name or "—",
            "Rows": self.row_count,
            "Columns": self.column_count,
            "Mapped columns": len(self.schema_map),
            "Unmapped columns": len(self.unmapped_columns),
        }
