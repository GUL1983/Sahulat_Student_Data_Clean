"""File-system helpers: extension checks, size checks and sheet discovery."""

from __future__ import annotations

import io
from pathlib import Path

from openpyxl import load_workbook

from utilities.constants import (
    EXCEL_EXTENSIONS,
    SUPPORTED_EXTENSIONS,
)
from utilities.exceptions import DataLoadError, UnsupportedFormatError


def file_extension(name: str) -> str:
    """Return the lower-case extension of *name*, including the dot."""
    return Path(str(name)).suffix.lower()


def is_supported_file(name: str) -> bool:
    """Return ``True`` when the file extension can be loaded."""
    return file_extension(name) in SUPPORTED_EXTENSIONS


def is_excel_file(name: str) -> bool:
    """Return ``True`` for spreadsheet files."""
    return file_extension(name) in EXCEL_EXTENSIONS


def validate_extension(name: str) -> str:
    """Validate a filename and return its extension.

    Raises:
        UnsupportedFormatError: when the extension is not supported.
    """
    extension = file_extension(name)
    if extension not in SUPPORTED_EXTENSIONS:
        supported = ", ".join(sorted(SUPPORTED_EXTENSIONS))
        raise UnsupportedFormatError(
            f"'{extension or name}' is not a supported file type. "
            f"Please upload one of: {supported}."
        )
    return extension


def validate_size(size_bytes: int, max_mb: int) -> None:
    """Raise when an uploaded file exceeds the configured limit."""
    limit = max_mb * 1024 * 1024
    if size_bytes > limit:
        raise DataLoadError(
            f"The file is {size_bytes / (1024 * 1024):.1f} MB which exceeds the "
            f"{max_mb} MB limit. Please split the dataset and try again."
        )


def excel_sheet_names(data: bytes) -> list[str]:
    """Return the sheet names of an in-memory workbook.

    Raises:
        DataLoadError: when the workbook cannot be opened.
    """
    try:
        workbook = load_workbook(io.BytesIO(data), read_only=True, data_only=True)
        try:
            return list(workbook.sheetnames)
        finally:
            workbook.close()
    except Exception as exc:  # noqa: BLE001 - surface a friendly error
        raise DataLoadError(f"The Excel file could not be opened: {exc}") from exc


def safe_filename(name: str, suffix: str) -> str:
    """Build a download filename from a dataset name and an extension."""
    stem = Path(str(name)).stem or "students"
    cleaned = "".join(char if char.isalnum() or char in "-_" else "_" for char in stem)
    return f"{cleaned}_cleaned{suffix}"
