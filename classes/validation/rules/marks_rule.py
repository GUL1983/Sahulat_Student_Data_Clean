"""Validate marks."""

from __future__ import annotations

from classes.validation.base_rule import BaseRule
from utilities.constants import SEVERITY_ERROR
from utilities.value_checks import to_number


class MarksRule(BaseRule):
    """Check that marks are numeric and inside the allowed range."""

    code = "marks"
    label = "Marks"
    severity = SEVERITY_ERROR
    column = "marks"

    def check(self, value: object) -> str | None:
        """Return a message when the mark is invalid."""
        number = to_number(value)
        if number is None:
            return "Marks must be a number"
        if not self._config.marks_are_valid(number):
            return (
                f"Marks must be between {self._config.marks_min:.0f} "
                f"and {self._config.marks_max:.0f}"
            )
        return None
