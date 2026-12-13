"""The report produced by one cleaning run."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone

import pandas as pd

from classes.models.cleaning_action import CleaningAction
from classes.models.comparison import ComparisonResult


@dataclass
class CleaningReport:
    """Aggregate of every action, the comparison and the run metadata."""

    dataset_name: str
    actions: list[CleaningAction] = field(default_factory=list)
    comparison: ComparisonResult | None = None
    started_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    finished_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    config_summary: dict[str, str] = field(default_factory=dict)
    notes: list[str] = field(default_factory=list)

    @property
    def duration_seconds(self) -> float:
        """Return how long the cleaning run took."""
        return max((self.finished_at - self.started_at).total_seconds(), 0.0)

    @property
    def executed(self) -> list[CleaningAction]:
        """Return the actions that actually changed something."""
        return [action for action in self.actions if action.affected > 0]

    @property
    def total_changes(self) -> int:
        """Return the sum of all affected rows/cells."""
        return sum(action.affected for action in self.actions)

    @property
    def score_before(self) -> float:
        """Return the quality score before cleaning."""
        return self.comparison.score_before if self.comparison else 0.0

    @property
    def score_after(self) -> float:
        """Return the quality score after cleaning."""
        return self.comparison.score_after if self.comparison else 0.0

    def actions_frame(self) -> pd.DataFrame:
        """Return the action log as a display DataFrame."""
        return pd.DataFrame([action.to_dict() for action in self.actions])

    def config_frame(self) -> pd.DataFrame:
        """Return the active options as a two-column table."""
        return pd.DataFrame(
            [{"Option": key, "Value": value} for key, value in self.config_summary.items()]
        )
