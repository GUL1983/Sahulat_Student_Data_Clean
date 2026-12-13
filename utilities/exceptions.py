"""Custom exception hierarchy for the application.

All errors raised by the domain layer derive from :class:`AppError` so the
Streamlit layer can catch one predictable type and show a friendly message
instead of leaking a traceback to the user.
"""

from __future__ import annotations


class AppError(Exception):
    """Base class for every handled application error."""


class UnsupportedFormatError(AppError):
    """Raised when a file extension is not supported."""


class DataLoadError(AppError):
    """Raised when a file cannot be parsed into a table."""


class EmptyDatasetError(AppError):
    """Raised when a dataset has no rows or no columns."""


class MissingColumnError(AppError):
    """Raised when required student columns are absent."""


class ExportError(AppError):
    """Raised when the cleaned dataset cannot be serialised."""
