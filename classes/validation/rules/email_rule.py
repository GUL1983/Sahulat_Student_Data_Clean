"""Validate e-mail addresses."""

from __future__ import annotations

from classes.validation.base_rule import BaseRule
from utilities.constants import SEVERITY_ERROR
from utilities.value_checks import is_valid_email


class EmailRule(BaseRule):
    """Check e-mail syntax and explain exactly what is wrong."""

    code = "email"
    label = "E-mail address"
    severity = SEVERITY_ERROR
    column = "email"

    def check(self, value: object) -> str | None:
        """Return a precise message when the address is invalid."""
        text = str(value).strip()
        if " " in text:
            return "E-mail contains spaces"
        if "@" not in text:
            return "E-mail is missing '@'"
        if text.count("@") > 1:
            return "E-mail contains more than one '@'"
        local, _, domain = text.partition("@")
        if not local:
            return "E-mail has nothing before '@'"
        if "." not in domain:
            return "E-mail domain has no dot"
        if domain.startswith(".") or domain.endswith("."):
            return "E-mail domain is malformed"
        if not is_valid_email(text):
            return "E-mail format is not valid"
        return None
