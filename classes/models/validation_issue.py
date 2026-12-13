"""Validation issue value objects and the aggregated result."""

from __future__ import annotations

from dataclasses import dataclass, field

import pandas as pd

from utilities.constants import (
    SEVERITY_ERROR,
    SEVERITY_INFO,
    SEVERITY_ORDER,
    SEVERITY_WARNING,
)


@dataclass(frozen=True)
class ValidationIssue:
    """A single problem found in one cell (or one duplicated key)."""

    rule: str
    label: str
    column: str
    severity: str
    message: str
    row: int | None = None
    value: str = ""

    def to_dict(self) -> dict[str, object]:
        """Return the issue as a flat dictionary for tables."""
        return {
            "Severity": self.severity,
            "Column": self.column,
            "Rule": self.label,
            "Row": self.row if self.row is not None else "—",
            "Value": self.value,
            "Problem": self.message,
        }


@dataclass
class ValidationResult:
    """Every issue produced by one validation run."""

    issues: list[ValidationIssue] = field(default_factory=list)
    checked_cells: int = 0
    rules_run: int = 0

    # -- counts ----------------------------------------------------------
    @property
    def total(self) -> int:
        """Return the number of issues."""
        return len(self.issues)

    @property
    def error_count(self) -> int:
        """Return the number of error-severity issues."""
        return sum(1 for issue in self.issues if issue.severity == SEVERITY_ERROR)

    @property
    def warning_count(self) -> int:
        """Return the number of warning-severity issues."""
        return sum(1 for issue in self.issues if issue.severity == SEVERITY_WARNING)

    @property
    def info_count(self) -> int:
        """Return the number of info-severity issues."""
        return sum(1 for issue in self.issues if issue.severity == SEVERITY_INFO)

    @property
    def is_clean(self) -> bool:
        """Return ``True`` when no error was found."""
        return self.error_count == 0

    # -- grouping --------------------------------------------------------
    def by_column(self) -> dict[str, int]:
        """Return issue counts grouped by column."""
        counts: dict[str, int] = {}
        for issue in self.issues:
            counts[issue.column] = counts.get(issue.column, 0) + 1
        return dict(sorted(counts.items(), key=lambda item: item[1], reverse=True))

    def by_severity(self) -> dict[str, int]:
        """Return issue counts grouped by severity."""
        return {
            SEVERITY_ERROR: self.error_count,
            SEVERITY_WARNING: self.warning_count,
            SEVERITY_INFO: self.info_count,
        }

    def by_rule(self) -> pd.DataFrame:
        """Return issue counts grouped by rule as a DataFrame."""
        counts: dict[str, tuple[str, int]] = {}
        for issue in self.issues:
            label, count = counts.get(issue.rule, (issue.label, 0))
            counts[issue.rule] = (label, count + 1)
        rows = [
            {"Rule": label, "Issues": count}
            for label, count in sorted(counts.values(), key=lambda item: item[1], reverse=True)
        ]
        return pd.DataFrame(rows, columns=["Rule", "Issues"])

    # -- presentation ----------------------------------------------------
    def to_frame(self) -> pd.DataFrame:
        """Return every issue as a display DataFrame, most severe first."""
        order = {severity: index for index, severity in enumerate(SEVERITY_ORDER)}
        ordered = sorted(
            self.issues,
            key=lambda issue: (order.get(issue.severity, 99), issue.column, issue.row or 0),
        )
        return pd.DataFrame([issue.to_dict() for issue in ordered])

    def filtered(
        self,
        severity: str | None = None,
        column: str | None = None,
        limit: int | None = None,
    ) -> "ValidationResult":
        """Return a new result containing only matching issues."""
        issues = [
            issue
            for issue in self.issues
            if (severity is None or issue.severity == severity)
            and (column is None or issue.column == column)
        ]
        if limit is not None:
            issues = issues[:limit]
        return ValidationResult(
            issues=issues,
            checked_cells=self.checked_cells,
            rules_run=self.rules_run,
        )
