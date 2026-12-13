"""Excel exporter built on OpenPyXL.

The workbook contains the cleaned data plus optional "Cleaning report",
"Issues" and "Options" sheets so a teacher or administrator can archive the
whole cleaning session in one file.
"""

from __future__ import annotations

import io
from datetime import date, datetime
from typing import Any, ClassVar

import numpy as np
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.worksheet import Worksheet

from classes.export.base_exporter import BaseExporter

HEADER_FILL = PatternFill("solid", fgColor="4F46E5")
HEADER_FONT = Font(color="FFFFFF", bold=True, size=11)
THIN_BORDER = Border(bottom=Side(style="thin", color="E2E8F0"))
MAX_COLUMN_WIDTH = 42
MIN_COLUMN_WIDTH = 10


class ExcelExporter(BaseExporter):
    """Write a formatted multi-sheet workbook."""

    format: ClassVar[str] = "xlsx"
    extension: ClassVar[str] = ".xlsx"
    mime: ClassVar[str] = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    label: ClassVar[str] = "Excel"

    def _write(
        self,
        dataframe: pd.DataFrame,
        *,
        report: pd.DataFrame | None = None,
        issues: pd.DataFrame | None = None,
        options: pd.DataFrame | None = None,
    ) -> bytes:
        workbook = Workbook()
        data_sheet = workbook.active
        data_sheet.title = "Cleaned data"
        self._write_sheet(data_sheet, dataframe)

        if report is not None and not report.empty:
            self._write_sheet(workbook.create_sheet("Cleaning report"), report)
        if issues is not None and not issues.empty:
            self._write_sheet(workbook.create_sheet("Issues"), issues)
        if options is not None and not options.empty:
            self._write_sheet(workbook.create_sheet("Options"), options)

        buffer = io.BytesIO()
        workbook.save(buffer)
        return buffer.getvalue()

    @classmethod
    def _write_sheet(cls, sheet: Worksheet, dataframe: pd.DataFrame) -> None:
        """Write one DataFrame with a styled header and sensible widths."""
        columns = [str(column) for column in dataframe.columns]

        for column_index, name in enumerate(columns, start=1):
            cell = sheet.cell(row=1, column=column_index, value=name)
            cell.fill = HEADER_FILL
            cell.font = HEADER_FONT
            cell.alignment = Alignment(vertical="center", horizontal="left")
            cell.border = THIN_BORDER

        for row_index, record in enumerate(dataframe.itertuples(index=False), start=2):
            for column_index, value in enumerate(record, start=1):
                sheet.cell(
                    row=row_index,
                    column=column_index,
                    value=_cell_value(value),
                )

        sheet.freeze_panes = "A2"
        if columns:
            sheet.auto_filter.ref = (
                f"A1:{get_column_letter(len(columns))}{len(dataframe) + 1}"
            )
        for index, name in enumerate(columns, start=1):
            width = cls._column_width(dataframe[name])
            sheet.column_dimensions[get_column_letter(index)].width = width

    @staticmethod
    def _column_width(series: pd.Series) -> int:
        """Pick a readable column width from the longest value."""
        longest = len(str(series.name))
        for value in series.head(200):
            text = "" if value is None else str(value)
            longest = max(longest, len(text))
        return max(MIN_COLUMN_WIDTH, min(longest + 2, MAX_COLUMN_WIDTH))


def _cell_value(value: Any) -> Any:
    """Convert pandas/NumPy scalars into values OpenPyXL can store."""
    if value is None:
        return None
    if isinstance(value, float) and pd.isna(value):
        return None
    if isinstance(value, (pd.Timestamp, datetime, date)):
        return value.to_pydatetime() if isinstance(value, pd.Timestamp) else value
    if isinstance(value, np.generic):
        return value.item()
    if isinstance(value, (list, dict, tuple)):
        return str(value)
    try:
        if pd.isna(value):
            return None
    except (TypeError, ValueError):
        pass
    return value
