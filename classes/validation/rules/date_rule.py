"""Validate dates such as the enrollment date."""

from __future__ import annotations

import pandas as pd

from classes.validation.base_rule import BaseRule
from utilities.constants import SEVERITY_WARNING
from utilities.value_checks import parse_date


class DateRule(BaseRule):
    """Check that a date is recognisable, not in the future and not too old."""

    code = "date"
    label = "Date"
    severity = SEVERITY_WARNING
    column = "enrollment_date"

    def check(self, value: object) -> str | None:
        """Return a message when the date is unusable."""
        parsed = parse_date(value)
        if parsed is None:
            return "Date is not recognisable"
        if parsed > pd.Timestamp.now().normalize():
            return "Date is in the future"
        if parsed.year < self._config.earliest_enrollment_year:
            return f"Date is before {self._config.earliest_enrollment_year}"
        return None
