"""Validate student names."""

from __future__ import annotations

from classes.validation.base_rule import BaseRule
from utilities.constants import SEVERITY_ERROR
from utilities.regex_patterns import NAME_PATTERN

#: Words that indicate a placeholder instead of a real name.
PLACEHOLDERS = frozenset({"test", "student", "name", "abc", "xyz", "unknown", "n a"})


class NameRule(BaseRule):
    """Check that a name looks like a human name."""

    code = "name"
    label = "Student name"
    severity = SEVERITY_ERROR
    column = "full_name"

    def check(self, value: object) -> str | None:
        """Return a message when the name is implausible."""
        text = str(value).strip()
        if len(text) < 2:
            return "Name is too short"
        if len(text) > 60:
            return "Name is longer than 60 characters"
        if any(character.isdigit() for character in text):
            return "Name contains digits"
        if not NAME_PATTERN.match(text):
            return "Name contains characters that are not allowed"
        letters = [character for character in text if character.isalpha()]
        if len(set(letters)) < 2:
            return "Name looks like a placeholder"
        if text.lower() in PLACEHOLDERS:
            return "Name looks like a placeholder"
        return None
