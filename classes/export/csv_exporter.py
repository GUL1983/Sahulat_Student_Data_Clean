"""CSV exporter."""

from __future__ import annotations

from typing import ClassVar

import pandas as pd

from classes.export.base_exporter import BaseExporter


class CSVExporter(BaseExporter):
    """Write UTF-8 CSV with a byte-order mark for Excel compatibility."""

    format: ClassVar[str] = "csv"
    extension: ClassVar[str] = ".csv"
    mime: ClassVar[str] = "text/csv"
    label: ClassVar[str] = "CSV"

    def _write(
        self,
        dataframe: pd.DataFrame,
        *,
        report: pd.DataFrame | None = None,
        issues: pd.DataFrame | None = None,
        options: pd.DataFrame | None = None,
    ) -> bytes:
        return dataframe.to_csv(index=False).encode("utf-8-sig")
