"""Typed application configuration.

A single frozen dataclass holds every tunable threshold.  Passing the config
object around (instead of reading globals) keeps the classes testable: a test
can build its own ``AppConfig`` with different limits.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class ScoreWeights:
    """Weights used by the data quality score (must sum to 1.0)."""

    completeness: float = 0.40
    uniqueness: float = 0.20
    validity: float = 0.25
    consistency: float = 0.15

    def total(self) -> float:
        """Return the sum of all weights."""
        return self.completeness + self.uniqueness + self.validity + self.consistency


@dataclass(frozen=True)
class AppConfig:
    """Immutable configuration shared by the domain classes."""

    app_name: str = "Sahulat"
    max_upload_mb: int = 200
    preview_rows: int = 100

    # Student domain limits -------------------------------------------------
    age_min: int = 4
    age_max: int = 100
    marks_min: float = 0.0
    marks_max: float = 100.0
    attendance_min: float = 0.0
    attendance_max: float = 100.0
    earliest_enrollment_year: int = 1990

    # Cleaning defaults -----------------------------------------------------
    missing_drop_column_threshold: float = 0.60
    missing_fill_constant: str = "Unknown"
    duplicate_keep: str = "first"

    # Quality score ---------------------------------------------------------
    weights: ScoreWeights = field(default_factory=ScoreWeights)

    def age_is_valid(self, age: float) -> bool:
        """Return ``True`` when *age* falls inside the allowed range."""
        return self.age_min <= age <= self.age_max

    def marks_are_valid(self, marks: float) -> bool:
        """Return ``True`` when *marks* fall inside the allowed range."""
        return self.marks_min <= marks <= self.marks_max


#: Default configuration instance used by the application.
CONFIG = AppConfig()
