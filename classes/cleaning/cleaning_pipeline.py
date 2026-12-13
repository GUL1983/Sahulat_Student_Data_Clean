"""The composite cleaning pipeline."""

from __future__ import annotations

from collections.abc import Sequence

import pandas as pd

from classes.cleaning.base_cleaner import BaseCleaner
from classes.cleaning.cleaners.category_normalizer import CategoryNormalizer
from classes.cleaning.cleaners.column_name_cleaner import ColumnNameCleaner
from classes.cleaning.cleaners.duplicate_cleaner import DuplicateCleaner
from classes.cleaning.cleaners.missing_value_cleaner import MissingValueCleaner
from classes.cleaning.cleaners.outlier_cleaner import OutlierCleaner
from classes.cleaning.cleaners.text_cleaner import TextCleaner
from classes.cleaning.cleaners.type_coercion_cleaner import TypeCoercionCleaner
from classes.cleaning.cleaners.value_correction_cleaner import ValueCorrectionCleaner
from classes.models.cleaning_action import CleaningAction
from classes.models.cleaning_config import CleaningConfig
from utilities.logger import get_logger

logger = get_logger(__name__)


class CleaningPipeline:
    """Run an ordered list of cleaners over a DataFrame.

    This is the *composite* pattern: the UI calls one ``run`` method, while the
    pipeline delegates to each cleaner through the abstract interface.
    """

    def __init__(self, cleaners: Sequence[BaseCleaner] | None = None) -> None:
        self._cleaners = list(cleaners) if cleaners is not None else []

    @property
    def cleaners(self) -> list[BaseCleaner]:
        """Return the cleaners in execution order."""
        return list(self._cleaners)

    def add(self, cleaner: BaseCleaner) -> "CleaningPipeline":
        """Append a cleaner and return the pipeline (fluent API)."""
        self._cleaners.append(cleaner)
        return self

    @classmethod
    def build_default(cls) -> "CleaningPipeline":
        """Return the standard cleaning order.

        Order matters: names are fixed first so later steps can rely on the
        canonical column names, text is tidied before values are parsed, and
        duplicates are removed last, once the rows are comparable.
        """
        return cls(
            [
                ColumnNameCleaner(),
                TextCleaner(),
                TypeCoercionCleaner(),
                CategoryNormalizer(),
                ValueCorrectionCleaner(),
                MissingValueCleaner(),
                DuplicateCleaner(),
                OutlierCleaner(),
            ]
        )

    def run(
        self, dataframe: pd.DataFrame, config: CleaningConfig
    ) -> tuple[pd.DataFrame, list[CleaningAction]]:
        """Apply every cleaner and return the cleaned frame plus the action log."""
        working = dataframe.copy(deep=True)
        actions: list[CleaningAction] = []

        for cleaner in self._cleaners:
            result = cleaner.clean(working, config)
            working = result.dataframe
            actions.append(result.action)

        logger.info(
            "Pipeline finished: %s actions, %s rows remaining",
            len(actions),
            len(working),
        )
        return working, actions

    def dry_run(
        self, dataframe: pd.DataFrame, config: CleaningConfig
    ) -> list[CleaningAction]:
        """Return the actions each cleaner *would* produce, without side effects."""
        working = dataframe.copy(deep=True)
        previews: list[CleaningAction] = []

        for cleaner in self._cleaners:
            previews.append(cleaner.preview(working, config))
            # Apply for real on the copy so the next preview sees the same data
            # the real run would see.
            working = cleaner.clean(working, config).dataframe

        return previews
