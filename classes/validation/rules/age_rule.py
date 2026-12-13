"""Validate student ages."""

from __future__ import annotations

from classes.validation.base_rule import BaseRule
from utilities.constants import SEVERITY_ERROR
from utilities.value_checks import to_number


class AgeRule(BaseRule):
    """Check that age is a whole number inside the configured range."""

    code = "age"
    label = "Age"
    severity = SEVERITY_ERROR
    column = "age"

    def check(self, value: object) -> str | None:
        """Return a message when the age is not plausible."""
        number = to_number(value)
        if number is None:
            return "Age is not a number"
        if abs(number - round(number)) > 0.001:
            return "Age must be a whole number"
        if not self._config.age_is_valid(number):
            return (
                f"Age must be between {self._config.age_min} "
                f"and {self._config.age_max}"
            )
        return None
