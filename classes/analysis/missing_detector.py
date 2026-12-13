"""Detect missing values, including textual placeholders such as ``"N/A"``."""

from __future__ import annotations

import pandas as pd

from utilities.value_checks import MISSING_TOKENS


class MissingDetector:
    """Count missing cells per column.

    A cell counts as missing when it is ``NaN``/``None`` *or* when it holds a
    placeholder token from :data:`utilities.value_checks.MISSING_TOKENS`.
    """

    def detect(self, dataframe: pd.DataFrame) -> dict[str, int]:
        """Return ``{column: missing_count}`` for every column."""
        mask = dataframe.isna()
        for column in dataframe.columns:
            series = dataframe[column]
            if pd.api.types.is_string_dtype(series) or series.dtype == object:
                lowered = series.astype("string").str.strip().str.lower()
                mask[column] = mask[column] | lowered.isin(MISSING_TOKENS)
        return {str(column): int(count) for column, count in mask.sum().items()}

    def total(self, dataframe: pd.DataFrame) -> int:
        """Return the total number of missing cells."""
        return sum(self.detect(dataframe).values())
