"""Required columns must not be empty."""

from __future__ import annotations

import numpy as np
import pandas as pd

from classes.models.student_schema import StudentSchema
from classes.models.validation_issue import ValidationIssue
from classes.validation.base_rule import BaseRule
from utilities.constants import SEVERITY_ERROR
from utilities.value_checks import is_missing


class RequiredFieldRule(BaseRule):
    """Flag empty values in the schema's required columns."""

    code = "required_field"
    label = "Required value"
    severity = SEVERITY_ERROR

    def target_columns(self, dataframe: pd.DataFrame) -> tuple[str, ...]:
        """Return the required columns that are present in the data."""
        return tuple(
            name for name in StudentSchema.required_names() if name in dataframe.columns
        )

    def applies_to(self, dataframe: pd.DataFrame) -> bool:
        """Return ``True`` when at least one required column is present."""
        return bool(self.target_columns(dataframe))

    def validate(self, dataframe: pd.DataFrame) -> list[ValidationIssue]:
        """Check every required column for empty cells."""
        issues: list[ValidationIssue] = []
        for column in self.target_columns(dataframe):
            for index, value in dataframe[column].items():
                if not is_missing(value):
                    continue
                row = int(index) + 1 if isinstance(index, (int, np.integer)) else None
                issues.append(
                    ValidationIssue(
                        rule=self.code,
                        label=self.label,
                        column=column,
                        severity=self.severity,
                        message="A required value is missing",
                        row=row,
                        value="",
                    )
                )
                if len(issues) >= self._max_issues:
                    return issues
        return issues

    def check(self, value: object) -> str | None:  # pragma: no cover - unused
        """Not used: the rule inspects nulls instead of values."""
        return None
