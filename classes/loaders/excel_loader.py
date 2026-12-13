"""Excel loader built on OpenPyXL."""

from __future__ import annotations

import io
from typing import ClassVar

import pandas as pd

from classes.loaders.base_loader import BaseLoader
from utilities.constants import EXCEL_EXTENSIONS
from utilities.exceptions import DataLoadError


class ExcelLoader(BaseLoader):
    """Read ``.xlsx``/``.xlsm`` workbooks, one sheet at a time."""

    extensions: ClassVar[tuple[str, ...]] = EXCEL_EXTENSIONS
    label: ClassVar[str] = "an Excel workbook"

    def _read(
        self,
        data: bytes,
        *,
        sheet_name: str | None = None,
        encoding: str | None = None,
    ) -> pd.DataFrame:
        try:
            return pd.read_excel(
                io.BytesIO(data),
                sheet_name=sheet_name if sheet_name not in (None, "") else 0,
                engine="openpyxl",
            )
        except ValueError as exc:
            raise DataLoadError(
                f"The sheet '{sheet_name}' could not be found in the workbook. "
                f"Details: {exc}"
            ) from exc
