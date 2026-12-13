"""Detect statistical outliers with the inter-quartile range rule."""

from __future__ import annotations

import pandas as pd


class OutlierDetector:
    """Flag values that sit far outside the column's normal range."""

    def mask(self, series: pd.Series, factor: float = 1.5) -> pd.Series:
        """Return a boolean mask of outliers in *series*."""
        numeric = pd.to_numeric(series, errors="coerce")
        if numeric.notna().sum() < 4:
            return pd.Series(False, index=series.index)
        first_quartile = numeric.quantile(0.25)
        third_quartile = numeric.quantile(0.75)
        spread = third_quartile - first_quartile
        if spread == 0:
            return pd.Series(False, index=series.index)
        lower = first_quartile - factor * spread
        upper = third_quartile + factor * spread
        return (numeric < lower) | (numeric > upper)

    def count(self, series: pd.Series, factor: float = 1.5) -> int:
        """Return how many outliers *series* contains."""
        return int(self.mask(series, factor).sum())

    def bounds(self, series: pd.Series, factor: float = 1.5) -> tuple[float, float]:
        """Return the ``(lower, upper)`` bounds used by the detector."""
        numeric = pd.to_numeric(series, errors="coerce").dropna()
        if numeric.empty:
            return (0.0, 0.0)
        first_quartile = numeric.quantile(0.25)
        third_quartile = numeric.quantile(0.75)
        spread = third_quartile - first_quartile
        return (
            float(first_quartile - factor * spread),
            float(third_quartile + factor * spread),
        )
