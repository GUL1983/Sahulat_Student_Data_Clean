"""Remove exact and business-key duplicate records."""

from __future__ import annotations

import pandas as pd

from classes.cleaning.base_cleaner import BaseCleaner
from classes.models.cleaning_config import CleaningConfig
from utilities.constants import UNIT_ROWS
from utilities.value_checks import is_missing

KEY_COLUMN = "student_id"


class DuplicateCleaner(BaseCleaner):
    """Drop exact duplicates and keep the most complete row per student ID."""

    name = "duplicates"
    label = "Remove duplicate records"
    unit = UNIT_ROWS

    def _apply(
        self, dataframe: pd.DataFrame, config: CleaningConfig
    ) -> tuple[pd.DataFrame, int, str]:
        if not config.remove_duplicates:
            return dataframe, 0, "Disabled by the user"
        if dataframe.empty:
            return dataframe, 0, "Dataset is empty"

        exact_removed = int(
            dataframe.duplicated(keep=config.duplicate_keep).sum()
        )
        dataframe = dataframe.drop_duplicates(keep=config.duplicate_keep)

        key_removed = 0
        if KEY_COLUMN in dataframe.columns:
            dataframe, key_removed = self._deduplicate_key(dataframe)

        total = exact_removed + key_removed
        if not total:
            return dataframe, 0, "No duplicate records found"

        details = f"{exact_removed} exact duplicate rows · {key_removed} duplicate student IDs"
        return dataframe, total, details

    @staticmethod
    def _deduplicate_key(dataframe: pd.DataFrame) -> tuple[pd.DataFrame, int]:
        """Keep the most complete row for each duplicated student ID."""
        has_key = ~dataframe[KEY_COLUMN].map(is_missing)
        keyed = dataframe[has_key]
        unkeyed = dataframe[~has_key]

        if keyed.empty or not keyed[KEY_COLUMN].duplicated().any():
            return dataframe, 0

        # Sort by the number of nulls (ascending) so the most complete row wins.
        null_counts = keyed.isna().sum(axis=1)
        ordered = keyed.assign(_nulls=null_counts).sort_values(
            "_nulls", kind="stable"
        )
        kept = ordered.drop_duplicates(subset=[KEY_COLUMN], keep="first")
        kept = kept.drop(columns=["_nulls"]).sort_index()

        result = pd.concat([kept, unkeyed]).sort_index()
        return result, len(keyed) - len(kept)
