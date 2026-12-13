"""Validate the format and uniqueness of student identifiers."""

from __future__ import annotations

import pandas as pd

from classes.models.validation_issue import ValidationIssue
from classes.validation.base_rule import BaseRule
from utilities.constants import SEVERITY_ERROR
from utilities.regex_patterns import STUDENT_ID_PATTERN
from utilities.value_checks import is_missing


class StudentIdRule(BaseRule):
    """Check the ID pattern and report identifiers used more than once."""

    code = "student_id"
    label = "Student ID"
    severity = SEVERITY_ERROR
    column = "student_id"

    def check(self, value: object) -> str | None:
        """Return a message when the ID has an unexpected format."""
        text = str(value).strip()
        if not STUDENT_ID_PATTERN.match(text):
            return "Student ID must be 3-20 letters, digits, '-' or '_'"
        return None

    def validate(self, dataframe: pd.DataFrame) -> list[ValidationIssue]:
        """Validate the format, then report duplicated identifiers."""
        issues = super().validate(dataframe)
        if not self.applies_to(dataframe):
            return issues

        values = dataframe[self._column].dropna().astype(str).str.strip()
        counts = values.value_counts()
        duplicates = counts[counts > 1]
        for value, count in duplicates.items():
            issues.append(
                ValidationIssue(
                    rule=self.code,
                    label="Duplicate student ID",
                    column=str(self._column),
                    severity=self.severity,
                    message=f"Student ID appears {int(count)} times",
                    row=None,
                    value=value,
                )
            )
            if len(issues) >= self._max_issues:
                break
        return issues
