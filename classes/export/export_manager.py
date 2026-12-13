"""Factory and payload object for dataset export."""

from __future__ import annotations

from dataclasses import dataclass
from typing import ClassVar

import pandas as pd

from classes.export.base_exporter import BaseExporter
from classes.export.csv_exporter import CSVExporter
from classes.export.excel_exporter import ExcelExporter
from utilities.constants import EXPORT_CSV, EXPORT_EXCEL
from utilities.exceptions import UnsupportedFormatError
from utilities.file_utils import safe_filename


@dataclass(frozen=True)
class ExportPayload:
    """Everything the download button needs."""

    data: bytes
    file_name: str
    mime: str
    label: str

    @property
    def size(self) -> int:
        """Return the payload size in bytes."""
        return len(self.data)


class ExportManager:
    """Choose the right exporter and build the download payload."""

    _EXPORTERS: ClassVar[dict[str, type[BaseExporter]]] = {
        EXPORT_CSV: CSVExporter,
        EXPORT_EXCEL: ExcelExporter,
    }

    def exporter_for(self, export_format: str) -> BaseExporter:
        """Return an exporter instance for *export_format*.

        Raises:
            UnsupportedFormatError: when the format is unknown.
        """
        exporter_class = self._EXPORTERS.get(export_format)
        if exporter_class is None:
            options = ", ".join(sorted(self._EXPORTERS))
            raise UnsupportedFormatError(
                f"'{export_format}' is not an export format. Choose one of: {options}."
            )
        return exporter_class()

    def export(
        self,
        dataframe: pd.DataFrame,
        export_format: str,
        *,
        base_name: str,
        report: pd.DataFrame | None = None,
        issues: pd.DataFrame | None = None,
        options: pd.DataFrame | None = None,
    ) -> ExportPayload:
        """Serialise *dataframe* and return a ready-to-download payload."""
        exporter = self.exporter_for(export_format)
        data = exporter.export(
            dataframe, report=report, issues=issues, options=options
        )
        return ExportPayload(
            data=data,
            file_name=safe_filename(base_name, exporter.extension),
            mime=exporter.mime,
            label=exporter.label,
        )

    @classmethod
    def formats(cls) -> tuple[str, ...]:
        """Return the supported export formats."""
        return tuple(cls._EXPORTERS)
