"""Inspect column dtypes and count values that cannot be coerced."""

from __future__ import annotations

from dataclasses import dataclass, field

import pandas as pd

from classes.models.column_spec import DATE, INTEGER, NUMBER
from classes.models.student_schema import StudentSchema
from utilities.value_checks import is_missing, to_number

#: Logical type names shown in the interface.
TYPE_LABELS = {
    "object": "text",
    "string": "text",
    "str": "text",
    "int64": "integer",
    "Int64": "integer",
    "float64": "number",
    "Float64": "number",
    "bool": "boolean",
    "boolean": "boolean",
    "datetime64[ns]": "date",
    "datetime64[us]": "date",
    "datetime64[ms]": "date",
    "category": "category",
}


@dataclass
class TypeFindings:
    """Result of the dtype inspection."""

    detected: dict[str, str] = field(default_factory=dict)
    expected: dict[str, str] = field(default_factory=dict)
    mismatched_cells: dict[str, int] = field(default_factory=dict)

    @property
    def total_mismatches(self) -> int:
        """Return the number of cells that cannot be coerced."""
        return sum(self.mismatched_cells.values())

    @property
    def columns_with_mismatches(self) -> list[str]:
        """Return the columns that contain uncoercible values."""
        return [name for name, count in self.mismatched_cells.items() if count]


class TypeInspector:
    """Check whether each column really holds what its name promises."""

    def detect(self, dataframe: pd.DataFrame) -> TypeFindings:
        """Inspect every column of *dataframe*."""
        findings = TypeFindings()
        for column in dataframe.columns:
            name = str(column)
            series = dataframe[column]
            findings.detected[name] = self._label(series)
            spec = StudentSchema.get(name)
            if spec is None:
                findings.expected[name] = findings.detected[name]
                continue
            findings.expected[name] = spec.dtype
            findings.mismatched_cells[name] = self._count_mismatches(series, spec.dtype)
        return findings

    @staticmethod
    def _label(series: pd.Series) -> str:
        """Return a friendly logical type for a pandas Series."""
        raw = str(series.dtype)
        if raw in TYPE_LABELS:
            return TYPE_LABELS[raw]
        if raw.startswith("datetime64"):
            return "date"
        if raw.startswith("int"):
            return "integer"
        if raw.startswith("float"):
            return "number"
        if pd.api.types.is_string_dtype(series) or series.dtype == object:
            return "text"
        return raw

    def _count_mismatches(self, series: pd.Series, expected: str) -> int:
        """Count non-empty cells that cannot be converted to *expected*."""
        if expected not in (INTEGER, NUMBER, DATE):
            return 0

        values = [value for value in series.tolist() if not is_missing(value)]
        if not values:
            return 0

        if expected in (INTEGER, NUMBER):
            return sum(1 for value in values if to_number(value) is None)

        parsed = pd.to_datetime(
            pd.Series(values), errors="coerce", format="mixed", dayfirst=False
        )
        return int(parsed.isna().sum())
