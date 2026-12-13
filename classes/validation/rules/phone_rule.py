"""Validate phone numbers."""

from __future__ import annotations

from classes.validation.base_rule import BaseRule
from utilities.constants import SEVERITY_WARNING
from utilities.value_checks import normalize_phone


class PhoneRule(BaseRule):
    """Check that a phone number can be normalised."""

    code = "phone"
    label = "Phone number"
    severity = SEVERITY_WARNING
    column = "phone"

    def check(self, value: object) -> str | None:
        """Return a message when the number is not usable."""
        text = str(value)
        if any(character.isalpha() for character in text):
            return "Phone number contains letters"
        if normalize_phone(text) is None:
            return "Phone number must contain 9 to 15 digits"
        return None
