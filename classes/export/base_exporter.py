"""Abstract exporter (template method)."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import ClassVar

import pandas as pd

from utilities.exceptions import ExportError


class BaseExporter(ABC):
    """Serialise a DataFrame to bytes in one file format."""

    format: ClassVar[str] = "base"
    extension: ClassVar[str] = ".bin"
    mime: ClassVar[str] = "application/octet-stream"
    label: ClassVar[str] = "File"

    def export(
        self,
        dataframe: pd.DataFrame,
        *,
        report: pd.DataFrame | None = None,
        issues: pd.DataFrame | None = None,
        options: pd.DataFrame | None = None,
    ) -> bytes:
        """Return the serialised file content.

        Raises:
            ExportError: when the data is empty or cannot be written.
        """
        if dataframe is None or dataframe.empty:
            raise ExportError(
                "There is no data to export. Please upload and clean a dataset first."
            )
        try:
            return self._write(
                dataframe, report=report, issues=issues, options=options
            )
        except ExportError:
            raise
        except Exception as exc:  # noqa: BLE001 - convert to a friendly error
            raise ExportError(
                f"The {self.label} file could not be created. Details: {exc}"
            ) from exc

    @abstractmethod
    def _write(
        self,
        dataframe: pd.DataFrame,
        *,
        report: pd.DataFrame | None = None,
        issues: pd.DataFrame | None = None,
        options: pd.DataFrame | None = None,
    ) -> bytes:
        """Write the bytes (implemented by each concrete exporter)."""
