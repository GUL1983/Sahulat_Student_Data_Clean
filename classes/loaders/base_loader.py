"""Abstract loader: the template method shared by CSV and Excel readers."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import ClassVar

import pandas as pd

from utilities.exceptions import DataLoadError, EmptyDatasetError
from utilities.logger import get_logger

logger = get_logger(__name__)


class BaseLoader(ABC):
    """Read raw bytes into a clean, non-empty DataFrame.

    Subclasses implement :meth:`_read`; the public :meth:`load` method applies
    the same post-processing to every format (header cleanup, empty-row
    removal, index reset and validation).  This is the *template method*
    pattern: the algorithm is fixed, the format-specific step is not.
    """

    extensions: ClassVar[tuple[str, ...]] = ()
    label: ClassVar[str] = "dataset"

    def load(
        self,
        data: bytes,
        *,
        file_name: str = "dataset",
        sheet_name: str | None = None,
        encoding: str | None = None,
    ) -> pd.DataFrame:
        """Load *data* and return a tidy DataFrame.

        Raises:
            DataLoadError: when the file cannot be parsed.
            EmptyDatasetError: when the file contains no data.
        """
        if not data:
            raise EmptyDatasetError("The uploaded file is empty (0 bytes).")

        try:
            dataframe = self._read(
                data, sheet_name=sheet_name, encoding=encoding
            )
        except (DataLoadError, EmptyDatasetError):
            raise
        except Exception as exc:  # noqa: BLE001 - convert to a friendly error
            raise DataLoadError(
                f"'{file_name}' could not be read as {self.label}. "
                f"Details: {exc}"
            ) from exc

        dataframe = self._post_process(dataframe)
        logger.info(
            "Loaded %s rows x %s columns from %s",
            len(dataframe),
            dataframe.shape[1],
            file_name,
        )
        return dataframe

    @abstractmethod
    def _read(
        self,
        data: bytes,
        *,
        sheet_name: str | None = None,
        encoding: str | None = None,
    ) -> pd.DataFrame:
        """Parse the raw bytes (implemented by each concrete loader)."""

    # -- shared post-processing -----------------------------------------
    @staticmethod
    def _post_process(dataframe: pd.DataFrame) -> pd.DataFrame:
        """Normalise headers, drop empty rows/columns and validate the shape."""
        result = dataframe.copy(deep=True)
        result.columns = [str(column).replace("\ufeff", "").strip() for column in result.columns]
        result = result.dropna(how="all").dropna(axis=1, how="all")
        result = result.reset_index(drop=True)

        if result.empty or result.shape[1] == 0:
            raise EmptyDatasetError(
                "The file does not contain any data rows or columns. "
                "Please check the file and upload it again."
            )
        return result
