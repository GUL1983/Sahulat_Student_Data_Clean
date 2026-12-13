"""User-selected cleaning options.

The Streamlit layer builds one :class:`CleaningConfig` from the widgets and
hands it to the pipeline.  Keeping the options in a plain dataclass means the
cleaning classes never import Streamlit.
"""

from __future__ import annotations

from dataclasses import dataclass

#: Strategies offered by the missing-value cleaner.
MISSING_STRATEGIES: tuple[str, ...] = (
    "auto",
    "drop_rows",
    "fill_median",
    "fill_mode",
    "fill_constant",
    "drop_columns",
)

MISSING_STRATEGY_LABELS: dict[str, str] = {
    "auto": "Automatic (best fit per column)",
    "drop_rows": "Drop rows with missing values",
    "fill_median": "Fill numeric columns with the median",
    "fill_mode": "Fill with the most frequent value",
    "fill_constant": "Fill with a constant value",
    "drop_columns": "Only drop columns above the threshold",
}

OUTLIER_ACTIONS: tuple[str, ...] = ("flag", "clip")


@dataclass
class CleaningConfig:
    """Every switch and threshold used by one cleaning run."""

    # Structure and text
    standardize_columns: bool = True
    trim_whitespace: bool = True
    standardize_case: bool = True
    coerce_types: bool = True
    normalize_categories: bool = True
    correct_values: bool = True

    # Missing values
    fill_missing: bool = True
    missing_strategy: str = "auto"
    missing_threshold: float = 0.60
    fill_constant: str = "Unknown"
    drop_missing_identity: bool = True

    # Duplicates
    remove_duplicates: bool = True
    duplicate_keep: str = "first"

    # Out-of-range values
    marks_out_of_range: str = "null"  # "null" clears, "clip" caps at the limit

    # Outliers
    handle_outliers: bool = False
    outlier_action: str = "flag"

    def describe(self) -> dict[str, str]:
        """Return the active options as a readable summary."""
        return {
            "Standardise column names": _yes_no(self.standardize_columns),
            "Trim whitespace": _yes_no(self.trim_whitespace),
            "Standardise text case": _yes_no(self.standardize_case),
            "Correct data types": _yes_no(self.coerce_types),
            "Normalise categories": _yes_no(self.normalize_categories),
            "Correct invalid values": _yes_no(self.correct_values),
            "Handle missing values": _yes_no(self.fill_missing),
            "Missing-value strategy": MISSING_STRATEGY_LABELS.get(
                self.missing_strategy, self.missing_strategy
            ),
            "Drop columns above": f"{self.missing_threshold * 100:.0f}% missing",
            "Remove duplicates": _yes_no(self.remove_duplicates),
            "Out-of-range marks": (
                "Clear value" if self.marks_out_of_range == "null" else "Clip to limit"
            ),
            "Handle outliers": _yes_no(self.handle_outliers),
        }


def _yes_no(flag: bool) -> str:
    """Return ``Yes``/``No`` for a boolean flag."""
    return "Yes" if flag else "No"
