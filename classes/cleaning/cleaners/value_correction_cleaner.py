"""Repair values that are valid text but invalid data (emails, ages, marks).

Invalid values are never guessed: an impossible e-mail, age or mark is replaced
with a missing value so the user can see exactly what still needs a human
decision.  Marks can optionally be clipped to the allowed range instead.
"""

from __future__ import annotations

import pandas as pd

from classes.cleaning.base_cleaner import BaseCleaner
from classes.models.cleaning_config import CleaningConfig
from utilities.config import CONFIG, AppConfig
from utilities.value_checks import is_missing, is_valid_email, normalize_phone


class ValueCorrectionCleaner(BaseCleaner):
    """Clear or clamp values that fail the business rules."""

    name = "values"
    label = "Correct invalid values"

    def __init__(self, app_config: AppConfig = CONFIG) -> None:
        self._app_config = app_config

    def _apply(
        self, dataframe: pd.DataFrame, config: CleaningConfig
    ) -> tuple[pd.DataFrame, int, str]:
        if not config.correct_values:
            return dataframe, 0, "Disabled by the user"

        changes = {
            "email": self._fix_emails(dataframe),
            "phone": self._fix_phones(dataframe),
            "age": self._fix_ages(dataframe),
            "marks": self._fix_marks(dataframe, config),
            "enrollment_date": self._fix_dates(dataframe),
        }

        details = [f"{column} ({count})" for column, count in changes.items() if count]
        total = sum(changes.values())
        summary = "Cleared or fixed " + ", ".join(details) if details else "No invalid values found"
        return dataframe, total, summary[:300]

    # -- individual fields ----------------------------------------------
    @staticmethod
    def _fix_emails(dataframe: pd.DataFrame) -> int:
        """Clear e-mail addresses that cannot be valid."""
        if "email" not in dataframe.columns:
            return 0
        series = dataframe["email"]
        invalid = series.map(
            lambda value: not is_missing(value) and not is_valid_email(value)
        )
        count = int(invalid.sum())
        if count:
            dataframe.loc[invalid, "email"] = pd.NA
        return count

    @staticmethod
    def _fix_phones(dataframe: pd.DataFrame) -> int:
        """Normalise phone numbers and clear unusable ones."""
        if "phone" not in dataframe.columns:
            return 0
        series = dataframe["phone"]
        normalized = series.map(
            lambda value: value if is_missing(value) else normalize_phone(value)
        )
        changed = int(
            (
                series.astype("string").fillna("")
                != normalized.astype("string").fillna("")
            ).sum()
        )
        if changed:
            dataframe["phone"] = normalized
        return changed

    def _fix_ages(self, dataframe: pd.DataFrame) -> int:
        """Clear ages outside the configured range or not whole numbers."""
        if "age" not in dataframe.columns:
            return 0
        numeric = pd.to_numeric(dataframe["age"], errors="coerce")
        invalid = numeric.notna() & (
            (numeric < self._app_config.age_min)
            | (numeric > self._app_config.age_max)
            | (numeric != numeric.round())
        )
        count = int(invalid.sum())
        if count:
            dataframe.loc[invalid, "age"] = pd.NA
        return count

    def _fix_marks(self, dataframe: pd.DataFrame, config: CleaningConfig) -> int:
        """Clear (or clip) marks outside the configured range."""
        if "marks" not in dataframe.columns:
            return 0
        numeric = pd.to_numeric(dataframe["marks"], errors="coerce")
        invalid = numeric.notna() & (
            (numeric < self._app_config.marks_min)
            | (numeric > self._app_config.marks_max)
        )
        count = int(invalid.sum())
        if not count:
            return 0
        if config.marks_out_of_range == "clip":
            dataframe["marks"] = numeric.clip(
                self._app_config.marks_min, self._app_config.marks_max
            )
        else:
            dataframe.loc[invalid, "marks"] = pd.NA
        return count

    def _fix_dates(self, dataframe: pd.DataFrame) -> int:
        """Clear dates in the future or before the supported history."""
        if "enrollment_date" not in dataframe.columns:
            return 0
        parsed = pd.to_datetime(
            dataframe["enrollment_date"], errors="coerce", format="mixed"
        )
        today = pd.Timestamp.now().normalize()
        invalid = parsed.notna() & (
            (parsed > today)
            | (parsed.dt.year < self._app_config.earliest_enrollment_year)
        )
        count = int(invalid.sum())
        if count:
            dataframe.loc[invalid, "enrollment_date"] = pd.NaT
        return count
