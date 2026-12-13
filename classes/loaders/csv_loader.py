"""CSV loader with an encoding fallback chain."""

from __future__ import annotations

import io
from typing import ClassVar

import pandas as pd

from classes.loaders.base_loader import BaseLoader
from utilities.constants import CSV_EXTENSIONS
from utilities.exceptions import DataLoadError
from utilities.logger import get_logger

logger = get_logger(__name__)

#: Encodings tried, in order, when the user does not pick one.
FALLBACK_ENCODINGS = ("utf-8-sig", "utf-8", "cp1252", "latin-1")


class CSVLoader(BaseLoader):
    """Read delimited text files (``.csv``/``.txt``)."""

    extensions: ClassVar[tuple[str, ...]] = CSV_EXTENSIONS
    label: ClassVar[str] = "a CSV file"

    def _read(
        self,
        data: bytes,
        *,
        sheet_name: str | None = None,
        encoding: str | None = None,
    ) -> pd.DataFrame:
        candidates = (
            (encoding,)
            if encoding and encoding not in ("auto", "")
            else FALLBACK_ENCODINGS
        )
        last_error: Exception | None = None

        for candidate in candidates:
            try:
                dataframe = pd.read_csv(io.BytesIO(data), encoding=candidate)
            except (UnicodeDecodeError, pd.errors.ParserError) as exc:
                last_error = exc
                continue

            # A single column usually means the delimiter was not a comma.
            if dataframe.shape[1] == 1:
                sniffed = self._retry_with_sniffed_separator(data, candidate)
                if sniffed is not None and sniffed.shape[1] > 1:
                    return sniffed
            return dataframe

        raise DataLoadError(
            "The CSV file could not be decoded. Tried encodings: "
            f"{', '.join(candidates)}. Last error: {last_error}"
        )

    @staticmethod
    def _retry_with_sniffed_separator(data: bytes, encoding: str) -> pd.DataFrame | None:
        """Retry a single-column read with automatic delimiter detection."""
        try:
            return pd.read_csv(
                io.BytesIO(data),
                encoding=encoding,
                sep=None,
                engine="python",
                on_bad_lines="skip",
            )
        except Exception:  # noqa: BLE001 - best effort only
            return None
