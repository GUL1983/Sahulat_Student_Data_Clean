"""Strategies for filling missing values (Strategy pattern).

Each strategy knows how to fill one Series.  The missing-value cleaner selects
a strategy at runtime based on the user's choice and the column's type, so the
fill algorithm can change without touching the cleaner itself.
"""

from __future__ import annotations

from abc import ABC, abstractmethod

import pandas as pd


class MissingStrategy(ABC):
    """Base class for a fill strategy."""

    name: str = "base"
    label: str = "Base"

    @abstractmethod
    def apply(self, series: pd.Series, constant: str) -> pd.Series:
        """Return a copy of *series* with missing values filled where possible."""

    @staticmethod
    def _numeric(series: pd.Series) -> pd.Series | None:
        """Return the numeric view of *series*, or ``None`` when not numeric."""
        converted = pd.to_numeric(series, errors="coerce")
        if converted.notna().sum() == 0:
            return None
        return converted


class MedianStrategy(MissingStrategy):
    """Fill numeric columns with their median."""

    name = "median"
    label = "Median"

    def apply(self, series: pd.Series, constant: str) -> pd.Series:
        """Fill with the median, leaving non-numeric columns untouched."""
        numeric = self._numeric(series)
        if numeric is None:
            return series
        median = numeric.median()
        if pd.isna(median):
            return series
        filled = numeric.fillna(median)
        return filled.round().astype("Int64") if _is_integer_like(series) else filled


class ModeStrategy(MissingStrategy):
    """Fill with the most frequent value."""

    name = "mode"
    label = "Most frequent"

    def apply(self, series: pd.Series, constant: str) -> pd.Series:
        """Fill with the mode when one exists."""
        modes = series.mode(dropna=True)
        if modes.empty:
            return series
        return series.fillna(modes.iloc[0])


class ConstantStrategy(MissingStrategy):
    """Fill with a user-supplied constant."""

    name = "constant"
    label = "Constant"

    def apply(self, series: pd.Series, constant: str) -> pd.Series:
        """Fill with *constant*, skipping numeric columns for text constants."""
        if pd.api.types.is_numeric_dtype(series):
            try:
                numeric_constant = float(str(constant).replace(",", ""))
            except ValueError:
                return series
            return series.fillna(numeric_constant)
        return series.fillna(constant)


class ForwardFillStrategy(MissingStrategy):
    """Carry the previous value forward, then backward."""

    name = "ffill"
    label = "Previous value"

    def apply(self, series: pd.Series, constant: str) -> pd.Series:
        """Fill using forward/backward propagation."""
        return series.ffill().bfill()


def _is_integer_like(series: pd.Series) -> bool:
    """Return ``True`` when the column is named like an integer column."""
    return series.name in ("age",)


#: Strategy registry used by the cleaner.
STRATEGIES: dict[str, MissingStrategy] = {
    strategy.name: strategy
    for strategy in (
        MedianStrategy(),
        ModeStrategy(),
        ConstantStrategy(),
        ForwardFillStrategy(),
    )
}


def get_strategy(name: str) -> MissingStrategy:
    """Return a strategy by name, falling back to the constant strategy."""
    return STRATEGIES.get(name, STRATEGIES["constant"])
