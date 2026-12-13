"""Standardise column names to the canonical snake_case form."""

from __future__ import annotations

import re

import pandas as pd

from classes.cleaning.base_cleaner import BaseCleaner
from classes.models.cleaning_config import CleaningConfig
from classes.models.student_schema import StudentSchema
from utilities.constants import UNIT_COLUMNS

_NON_ALNUM = re.compile(r"[^a-z0-9]+")


def to_snake_case(name: str) -> str:
    """Convert an arbitrary header to ``snake_case``."""
    text = str(name).strip().lower()
    text = _NON_ALNUM.sub("_", text).strip("_")
    return text or "column"


class ColumnNameCleaner(BaseCleaner):
    """Rename every header to its canonical or snake_case form."""

    name = "column_names"
    label = "Standardise column names"
    unit = UNIT_COLUMNS

    def _apply(
        self, dataframe: pd.DataFrame, config: CleaningConfig
    ) -> tuple[pd.DataFrame, int, str]:
        if not config.standardize_columns:
            return dataframe, 0, "Disabled by the user"

        renames: dict[str, str] = {}
        for column in dataframe.columns:
            canonical = StudentSchema.resolve(column)
            target = canonical or to_snake_case(column)
            if target != column:
                renames[column] = target

        if not renames:
            return dataframe, 0, "All column names already standard"

        dataframe = dataframe.rename(columns=renames)
        dataframe.columns = _deduplicate(dataframe.columns)
        details = ", ".join(f"{old} → {new}" for old, new in renames.items())
        return dataframe, len(renames), details[:300]


def _deduplicate(columns: pd.Index) -> list[str]:
    """Make column names unique by appending a numeric suffix."""
    seen: dict[str, int] = {}
    result: list[str] = []
    for column in columns:
        name = str(column)
        if name in seen:
            seen[name] += 1
            result.append(f"{name}_{seen[name]}")
        else:
            seen[name] = 0
            result.append(name)
    return result
