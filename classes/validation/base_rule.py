"""Abstract validation rule (template method).

A concrete rule only implements :meth:`check`, which inspects one value and
returns a human message when the value is wrong.  The base class handles the
column lookup, null skipping, row numbering and issue construction, so every
rule behaves consistently.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import ClassVar

import numpy as np
import pandas as pd

from classes.models.validation_issue import ValidationIssue
from utilities.config import CONFIG, AppConfig
from utilities.constants import SEVERITY_ERROR
from utilities.formatting import truncate
from utilities.value_checks import is_missing


class BaseRule(ABC):
    """Base class for a single validation concern."""

    code: ClassVar[str] = "base"
    label: ClassVar[str] = "Base rule"
    severity: ClassVar[str] = SEVERITY_ERROR
    column: ClassVar[str | None] = None

    def __init__(
        self,
        column: str | None = None,
        config: AppConfig = CONFIG,
        max_issues: int = 500,
    ) -> None:
        self._column = column if column is not None else type(self).column
        self._config = config
        self._max_issues = max_issues

    # -- public API ------------------------------------------------------
    @property
    def column_name(self) -> str | None:
        """Return the column this rule validates (``None`` for whole-row rules)."""
        return self._column

    def target_columns(self, dataframe: pd.DataFrame) -> tuple[str, ...]:
        """Return the columns this rule reads, for the validity denominator."""
        if self._column and self._column in dataframe.columns:
            return (self._column,)
        return ()

    def applies_to(self, dataframe: pd.DataFrame) -> bool:
        """Return ``True`` when the rule's column exists in the data."""
        return self._column is not None and self._column in dataframe.columns

    def validate(self, dataframe: pd.DataFrame) -> list[ValidationIssue]:
        """Return every issue found in the rule's column."""
        if not self.applies_to(dataframe):
            return []

        issues: list[ValidationIssue] = []
        for index, value in dataframe[self._column].items():
            if is_missing(value):
                continue
            problem = self.check(value)
            if problem:
                issues.append(self._build_issue(index, value, problem))
                if len(issues) >= self._max_issues:
                    break
        return issues

    @abstractmethod
    def check(self, value: object) -> str | None:
        """Return an error message when *value* is invalid, otherwise ``None``."""

    # -- helpers ---------------------------------------------------------
    def _build_issue(
        self, index: object, value: object, message: str
    ) -> ValidationIssue:
        """Create a :class:`ValidationIssue` with a 1-based row number."""
        row: int | None = None
        if isinstance(index, (int, np.integer)):
            row = int(index) + 1
        return ValidationIssue(
            rule=self.code,
            label=self.label,
            column=str(self._column),
            severity=self.severity,
            message=message,
            row=row,
            value=truncate(value, 40),
        )
