"""Fill, drop or flag missing values."""

from __future__ import annotations

import pandas as pd

from classes.cleaning.base_cleaner import BaseCleaner
from classes.cleaning.strategies.missing_strategies import (
    MissingStrategy,
    get_strategy,
)
from classes.models.cleaning_config import CleaningConfig
from classes.models.column_spec import CATEGORY, DATE, INTEGER, NUMBER
from classes.models.student_schema import StudentSchema
from utilities.constants import UNIT_CHANGES
from utilities.value_checks import is_missing

#: Columns that identify a student and must never be invented.
PROTECTED_COLUMNS = frozenset({"student_id", "full_name", "email", "phone"})


class MissingValueCleaner(BaseCleaner):
    """Apply the chosen missing-value strategy to every column."""

    name = "missing"
    label = "Handle missing values"
    unit = UNIT_CHANGES

    def _apply(
        self, dataframe: pd.DataFrame, config: CleaningConfig
    ) -> tuple[pd.DataFrame, int, str]:
        if not config.fill_missing:
            return dataframe, 0, "Disabled by the user"

        dropped_columns: list[str] = []
        dropped_rows = 0
        filled_cells = 0

        if config.missing_strategy == "drop_rows":
            mask = dataframe.map(is_missing).any(axis=1)
            dropped_rows = int(mask.sum())
            dataframe = dataframe[~mask]

        if config.missing_strategy in ("auto", "drop_columns"):
            dataframe, dropped_columns = self._drop_sparse_columns(
                dataframe, config.missing_threshold
            )

        if config.drop_missing_identity and config.missing_strategy != "drop_rows":
            identity = [
                column
                for column in ("student_id", "full_name")
                if column in dataframe.columns
            ]
            if identity:
                mask = dataframe[identity].map(is_missing).any(axis=1)
                dropped_rows += int(mask.sum())
                dataframe = dataframe[~mask]

        if config.missing_strategy != "drop_rows":
            filled_cells = self._fill_columns(dataframe, config)

        total = filled_cells + dropped_rows + len(dropped_columns)
        details = []
        if filled_cells:
            details.append(f"filled {filled_cells:,} cells")
        if dropped_rows:
            details.append(f"dropped {dropped_rows:,} rows")
        if dropped_columns:
            details.append("dropped columns: " + ", ".join(dropped_columns))

        summary = " · ".join(details) if details else "No missing values to handle"
        return dataframe, total, summary[:300]

    # -- helpers ---------------------------------------------------------
    @staticmethod
    def _drop_sparse_columns(
        dataframe: pd.DataFrame, threshold: float
    ) -> tuple[pd.DataFrame, list[str]]:
        """Drop non-required columns whose missing ratio exceeds *threshold*."""
        if dataframe.empty:
            return dataframe, []

        dropped: list[str] = []
        for column in list(dataframe.columns):
            if column in StudentSchema.required_names():
                continue
            ratio = float(dataframe[column].map(is_missing).mean())
            if ratio > threshold:
                dataframe = dataframe.drop(columns=[column])
                dropped.append(str(column))
        return dataframe, dropped

    def _fill_columns(self, dataframe: pd.DataFrame, config: CleaningConfig) -> int:
        """Fill missing cells in place and return how many were filled."""
        filled = 0
        for column in dataframe.columns:
            if column in PROTECTED_COLUMNS:
                continue

            series = dataframe[column]
            missing_mask = series.map(is_missing)
            missing_before = int(missing_mask.sum())
            if not missing_before:
                continue

            # ``fillna`` only understands NaN/None, so textual placeholders
            # such as "" or "N/A" are normalised to NA first.
            series = series.mask(missing_mask, pd.NA)
            strategy = self._strategy_for(series, config.missing_strategy)
            if strategy is None:
                continue

            dataframe[column] = strategy.apply(series, config.fill_constant)
            missing_after = int(dataframe[column].map(is_missing).sum())
            filled += max(missing_before - missing_after, 0)
        return filled

    @staticmethod
    def _strategy_for(series: pd.Series, mode: str) -> MissingStrategy | None:
        """Return the strategy to use for one column."""
        if mode == "fill_median":
            return get_strategy("median")
        if mode == "fill_mode":
            return get_strategy("mode")
        if mode == "fill_constant":
            return get_strategy("constant")
        if mode != "auto":
            return None

        spec = StudentSchema.get(str(series.name))
        if spec is not None:
            if spec.dtype in (INTEGER, NUMBER):
                return get_strategy("median")
            if spec.dtype == DATE:
                return None
            if spec.dtype == CATEGORY:
                return get_strategy("mode")
            return get_strategy("constant")

        if pd.api.types.is_numeric_dtype(series):
            return get_strategy("median")
        return get_strategy("constant")
