"""The canonical student schema.

``StudentSchema`` is the single registry of the columns the application
understands.  Adding a column means adding one :class:`ColumnSpec` here; every
other class (mapper, validator, cleaner, UI) picks it up automatically.
"""

from __future__ import annotations

from functools import lru_cache
from typing import ClassVar

from classes.models.column_spec import (
    CATEGORY,
    DATE,
    INTEGER,
    NUMBER,
    TEXT,
    ColumnSpec,
)
from utilities.column_aliases import COLUMN_ALIASES, normalize_header


def _spec(
    name: str,
    dtype: str,
    *,
    required: bool = False,
    minimum: float | None = None,
    maximum: float | None = None,
    allowed: tuple[str, ...] = (),
    description: str = "",
) -> ColumnSpec:
    """Build a :class:`ColumnSpec` using the shared alias table."""
    return ColumnSpec(
        name=name,
        dtype=dtype,
        required=required,
        aliases=COLUMN_ALIASES.get(name, ()),
        minimum=minimum,
        maximum=maximum,
        allowed_values=allowed,
        description=description,
    )


class StudentSchema:
    """Registry of canonical student columns and their metadata."""

    _SPECS: ClassVar[tuple[ColumnSpec, ...]] = (
        _spec("student_id", TEXT, required=True, description="Unique student identifier"),
        _spec("full_name", TEXT, required=True, description="Student full name"),
        _spec("email", TEXT, description="Contact e-mail address"),
        _spec("age", INTEGER, minimum=4, maximum=100, description="Age in years"),
        _spec("phone", TEXT, description="Mobile phone number"),
        _spec("class", CATEGORY, description="Class or grade level"),
        _spec("section", CATEGORY, description="Class section"),
        _spec(
            "gender",
            CATEGORY,
            allowed=("Male", "Female", "Other"),
            description="Gender",
        ),
        _spec("marks", NUMBER, minimum=0, maximum=100, description="Obtained marks"),
        _spec(
            "attendance_pct",
            NUMBER,
            minimum=0,
            maximum=100,
            description="Attendance percentage",
        ),
        _spec("enrollment_date", DATE, description="Date of enrollment"),
        _spec("city", TEXT, description="City or district"),
    )

    @classmethod
    def specs(cls) -> tuple[ColumnSpec, ...]:
        """Return every column specification."""
        return cls._SPECS

    @classmethod
    def names(cls) -> tuple[str, ...]:
        """Return the canonical column names in display order."""
        return tuple(spec.name for spec in cls._SPECS)

    @classmethod
    def required_names(cls) -> tuple[str, ...]:
        """Return the names of the columns a dataset must contain."""
        return tuple(spec.name for spec in cls._SPECS if spec.required)

    @classmethod
    def numeric_names(cls) -> tuple[str, ...]:
        """Return columns that hold numbers."""
        return tuple(spec.name for spec in cls._SPECS if spec.dtype in (INTEGER, NUMBER))

    @classmethod
    def text_names(cls) -> tuple[str, ...]:
        """Return columns that hold free text."""
        return tuple(spec.name for spec in cls._SPECS if spec.dtype == TEXT)

    @classmethod
    def get(cls, name: str) -> ColumnSpec | None:
        """Return the spec for *name* (case insensitive)."""
        key = normalize_header(name)
        for spec in cls._SPECS:
            if normalize_header(spec.name) == key:
                return spec
        return None

    @classmethod
    def resolve(cls, header: object) -> str | None:
        """Map a raw header to a canonical column name.

        Returns ``None`` when no alias matches.
        """
        return _alias_lookup().get(normalize_header(header))

    @classmethod
    def missing_required(cls, columns: object) -> list[str]:
        """Return required canonical columns absent from *columns*."""
        present = {normalize_header(column) for column in columns}
        missing: list[str] = []
        for spec in cls._SPECS:
            if spec.required and normalize_header(spec.name) not in present:
                missing.append(spec.name)
        return missing


@lru_cache(maxsize=1)
def _alias_lookup() -> dict[str, str]:
    """Build (once) a normalised alias -> canonical name lookup table."""
    lookup: dict[str, str] = {}
    for spec in StudentSchema.specs():
        for key in spec.comparison_keys():
            lookup.setdefault(key, spec.name)
    return lookup
