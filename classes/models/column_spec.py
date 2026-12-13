"""The contract for a single student column."""

from __future__ import annotations

from dataclasses import dataclass

from utilities.column_aliases import COLUMN_LABELS, normalize_header

#: Logical dtypes understood by the application.
TEXT = "text"
INTEGER = "integer"
NUMBER = "number"
DATE = "date"
CATEGORY = "category"


@dataclass(frozen=True)
class ColumnSpec:
    """Describe one canonical student column.

    The spec is a value object: it is immutable, hashable and carries both the
    validation metadata (range, allowed values) and the alias list used by the
    schema mapper.
    """

    name: str
    dtype: str = TEXT
    required: bool = False
    aliases: tuple[str, ...] = ()
    minimum: float | None = None
    maximum: float | None = None
    allowed_values: tuple[str, ...] = ()
    description: str = ""

    @property
    def label(self) -> str:
        """Return the human readable column label."""
        return COLUMN_LABELS.get(self.name, self.name.replace("_", " ").title())

    def comparison_keys(self) -> set[str]:
        """Return every normalised spelling that identifies this column."""
        keys = {normalize_header(self.name)}
        keys.update(normalize_header(alias) for alias in self.aliases)
        return keys
