"""Convert text columns into real numbers and dates."""

from __future__ import annotations

import pandas as pd

from classes.cleaning.base_cleaner import BaseCleaner
from classes.models.cleaning_config import CleaningConfig
from classes.models.column_spec import DATE, INTEGER, NUMBER
from classes.models.student_schema import StudentSchema
from utilities.value_checks import to_number


class TypeCoercionCleaner(BaseCleaner):
    """Give numeric and date columns their proper dtype."""

    name = "types"
    label = "Correct data types"

    def _apply(
        self, dataframe: pd.DataFrame, config: CleaningConfig
    ) -> tuple[pd.DataFrame, int, str]:
        if not config.coerce_types:
            return dataframe, 0, "Disabled by the user"

        converted: list[str] = []
        affected = 0

        for column in dataframe.columns:
            spec = StudentSchema.get(str(column))
            if spec is None:
                continue

            series = dataframe[column]
            text_cells = int(series.map(lambda value: isinstance(value, str)).sum())

            if spec.dtype in (INTEGER, NUMBER):
                numeric = pd.to_numeric(series.map(to_number), errors="coerce")
                if spec.dtype == INTEGER:
                    numeric = numeric.round().astype("Int64")
                if not numeric.equals(series):
                    dataframe[column] = numeric
                    converted.append(f"{column} → {numeric.dtype}")
                    affected += text_cells
            elif spec.dtype == DATE:
                parsed = pd.to_datetime(
                    series, errors="coerce", format="mixed", dayfirst=False
                )
                if not parsed.equals(series):
                    dataframe[column] = parsed
                    converted.append(f"{column} → date")
                    affected += text_cells

        details = (
            "Converted " + ", ".join(converted) if converted else "Types already correct"
        )
        return dataframe, affected, details[:300]
