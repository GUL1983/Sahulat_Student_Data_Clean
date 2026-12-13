"""Records of what a cleaning step did."""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd


@dataclass(frozen=True)
class CleaningAction:
    """The outcome of one cleaning step."""

    step: str
    label: str
    affected: int
    unit: str
    details: str = ""
    skipped: bool = False
    preview: bool = False

    @property
    def status(self) -> str:
        """Return a short status word for tables and badges."""
        if self.preview:
            return "Would change" if self.affected else "No change"
        return "Skipped" if self.skipped else "Applied"

    def summary(self) -> str:
        """Return a one-line human summary."""
        if not self.affected:
            return f"{self.label}: nothing to change"
        return f"{self.label}: {self.affected:,} {self.unit}"

    def to_dict(self) -> dict[str, object]:
        """Return the action as a flat dictionary for tables."""
        return {
            "Step": self.label,
            "Status": self.status,
            "Affected": self.affected,
            "Unit": self.unit,
            "Details": self.details,
        }


@dataclass
class CleaningResult:
    """The cleaned DataFrame plus the action that produced it."""

    dataframe: pd.DataFrame
    action: CleaningAction
