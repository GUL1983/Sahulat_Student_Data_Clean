"""Trim, collapse and re-case text values."""

from __future__ import annotations

import pandas as pd

from classes.cleaning.base_cleaner import BaseCleaner
from classes.models.cleaning_config import CleaningConfig
from utilities.value_checks import collapse_whitespace, title_case_name

#: Columns whose values are always lower-case.
LOWERCASE_COLUMNS = {"email"}

#: Columns whose values are title-cased.
TITLECASE_COLUMNS = {"full_name", "city"}


class TextCleaner(BaseCleaner):
    """Remove stray spaces and standardise the case of text columns."""

    name = "text"
    label = "Clean text values"

    def _apply(
        self, dataframe: pd.DataFrame, config: CleaningConfig
    ) -> tuple[pd.DataFrame, int, str]:
        if not (config.trim_whitespace or config.standardize_case):
            return dataframe, 0, "Disabled by the user"

        changed = 0
        touched: list[str] = []

        for column in dataframe.columns:
            series = dataframe[column]
            if not (pd.api.types.is_string_dtype(series) or series.dtype == object):
                continue

            cleaned = series.map(lambda value: self._clean(value, str(column), config))
            differences = int(
                (
                    series.astype("string").fillna("")
                    != cleaned.astype("string").fillna("")
                ).sum()
            )
            if differences:
                dataframe[column] = cleaned
                changed += differences
                touched.append(f"{column} ({differences})")

        details = "Updated " + ", ".join(touched) if touched else "No text changes needed"
        return dataframe, changed, details[:300]

    @staticmethod
    def _clean(value: object, column: str, config: CleaningConfig) -> object:
        """Clean one value according to the column rules."""
        if not isinstance(value, str):
            return value
        text = collapse_whitespace(value) if config.trim_whitespace else value
        if not config.standardize_case:
            return text
        if column in LOWERCASE_COLUMNS:
            return str(text).lower()
        if column in TITLECASE_COLUMNS:
            return title_case_name(text)
        return text
