"""Abstract cleaning step (template method + strategy).

A cleaner receives a DataFrame copy, transforms it and returns a
:class:`CleaningResult` containing the new frame and an audit record.  The
public :meth:`clean` and :meth:`preview` methods are final: subclasses only
implement :meth:`_apply`.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import ClassVar

import pandas as pd

from classes.models.cleaning_action import CleaningAction, CleaningResult
from classes.models.cleaning_config import CleaningConfig
from utilities.constants import UNIT_CELLS


class BaseCleaner(ABC):
    """Base class for one cleaning responsibility."""

    name: ClassVar[str] = "base"
    label: ClassVar[str] = "Base cleaner"
    unit: ClassVar[str] = UNIT_CELLS

    def clean(self, dataframe: pd.DataFrame, config: CleaningConfig) -> CleaningResult:
        """Apply the cleaner to a copy of *dataframe*."""
        working = dataframe.copy(deep=True)
        cleaned, affected, details = self._apply(working, config)
        action = CleaningAction(
            step=self.name,
            label=self.label,
            affected=int(affected),
            unit=self.unit,
            details=details,
            skipped=int(affected) == 0,
        )
        return CleaningResult(dataframe=cleaned, action=action)

    def preview(self, dataframe: pd.DataFrame, config: CleaningConfig) -> CleaningAction:
        """Return the action that :meth:`clean` *would* produce."""
        _, affected, details = self._apply(dataframe.copy(deep=True), config)
        return CleaningAction(
            step=self.name,
            label=self.label,
            affected=int(affected),
            unit=self.unit,
            details=details,
            skipped=int(affected) == 0,
            preview=True,
        )

    @abstractmethod
    def _apply(
        self, dataframe: pd.DataFrame, config: CleaningConfig
    ) -> tuple[pd.DataFrame, int, str]:
        """Transform *dataframe* in place and return (frame, affected, details)."""
