"""Factory that selects a loader from the file extension."""

from __future__ import annotations

from classes.loaders.base_loader import BaseLoader
from classes.loaders.csv_loader import CSVLoader
from classes.loaders.excel_loader import ExcelLoader
from utilities.exceptions import UnsupportedFormatError
from utilities.file_utils import file_extension, validate_extension


class LoaderFactory:
    """Create the right :class:`BaseLoader` for a filename.

    The Streamlit layer never names a concrete loader; it asks the factory and
    then talks to the abstract interface (polymorphism + dependency inversion).
    """

    _LOADERS: tuple[type[BaseLoader], ...] = (CSVLoader, ExcelLoader)

    @classmethod
    def create(cls, file_name: str) -> BaseLoader:
        """Return a loader instance for *file_name*.

        Raises:
            UnsupportedFormatError: for unsupported extensions.
        """
        extension = validate_extension(file_name)
        for loader_class in cls._LOADERS:
            if extension in loader_class.extensions:
                return loader_class()
        raise UnsupportedFormatError(
            f"No loader is registered for '{extension}' files."
        )

    @classmethod
    def supported_extensions(cls) -> tuple[str, ...]:
        """Return every extension the factory can handle."""
        extensions: list[str] = []
        for loader_class in cls._LOADERS:
            extensions.extend(loader_class.extensions)
        return tuple(sorted(extensions))

    @staticmethod
    def extension_of(file_name: str) -> str:
        """Return the extension of *file_name* (convenience re-export)."""
        return file_extension(file_name)
