"""Handle statistical outliers in numeric columns."""

from __future__ import annotations

import pandas as pd

from classes.analysis.outlier_detector import OutlierDetector
from classes.cleaning.base_cleaner import BaseCleaner
from classes.models.cleaning_config import CleaningConfig
from utilities.constants import UNIT_CELLS

#: Columns that are checked for outliers.
TARGET_COLUMNS = ("marks", "attendance_pct", "age")


class OutlierCleaner(BaseCleaner):
    """Flag or clip values that sit far outside the normal range."""

    name = "outliers"
    label = "Handle outliers"
    unit = UNIT_CELLS

    def __init__(self) -> None:
        self._detector = OutlierDetector()

    def _apply(
        self, dataframe: pd.DataFrame, config: CleaningConfig
    ) -> tuple[pd.DataFrame, int, str]:
        if not config.handle_outliers:
            return dataframe, 0, "Disabled by the user"

        flagged: list[str] = []
        clipped = 0

        for column in TARGET_COLUMNS:
            if column not in dataframe.columns:
                continue
            mask = self._detector.mask(dataframe[column])
            count = int(mask.sum())
            if not count:
                continue

            if config.outlier_action == "clip":
                lower, upper = self._detector.bounds(dataframe[column])
                dataframe[column] = pd.to_numeric(
                    dataframe[column], errors="coerce"
                ).clip(lower, upper)
                clipped += count
            else:
                flagged.append(f"{column} ({count})")

        if config.outlier_action == "clip":
            summary = (
                f"Clipped {clipped} values to the normal range"
                if clipped
                else "No outliers found"
            )
            return dataframe, clipped, summary

        summary = (
            "Flagged " + ", ".join(flagged) + " (values left unchanged)"
            if flagged
            else "No outliers found"
        )
        return dataframe, 0, summary
