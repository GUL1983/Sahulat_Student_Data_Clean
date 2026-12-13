"""Normalise free-text categories such as gender, class and section."""

from __future__ import annotations

import re

import pandas as pd

from classes.cleaning.base_cleaner import BaseCleaner
from classes.models.cleaning_config import CleaningConfig
from utilities.regex_patterns import ROMAN_NUMERALS
from utilities.value_checks import collapse_whitespace, is_missing

GENDER_MAP: dict[str, str] = {
    "m": "Male",
    "male": "Male",
    "boy": "Male",
    "b": "Male",
    "f": "Female",
    "female": "Female",
    "girl": "Female",
    "g": "Female",
    "o": "Other",
    "other": "Other",
    "others": "Other",
    "non binary": "Other",
    "nonbinary": "Other",
}

_CLASS_PREFIX = re.compile(r"\b(class|grade|std|standard)\b", re.IGNORECASE)
_DIGITS = re.compile(r"\d+")


def normalize_gender(value: object) -> str | None:
    """Return the canonical gender, or ``None`` when unknown."""
    text = collapse_whitespace(value)
    if not isinstance(text, str) or is_missing(text):
        return None
    return GENDER_MAP.get(text.lower().replace("-", " ").strip())


def normalize_class(value: object) -> str | None:
    """Return a canonical class label (``"Class 10"`` -> ``"10"``)."""
    text = collapse_whitespace(value)
    if not isinstance(text, str) or is_missing(text):
        return None

    stripped = _CLASS_PREFIX.sub("", text).strip()
    match = _DIGITS.search(stripped)
    if match:
        return str(int(match.group()))

    upper = stripped.upper()
    if upper in ROMAN_NUMERALS:
        return str(ROMAN_NUMERALS[upper])

    return stripped.title()


def normalize_section(value: object) -> str | None:
    """Return an upper-case section letter."""
    text = collapse_whitespace(value)
    if not isinstance(text, str) or is_missing(text):
        return None
    return text.upper()[:2]


class CategoryNormalizer(BaseCleaner):
    """Map inconsistent category spellings onto one vocabulary."""

    name = "categories"
    label = "Normalise categories"

    def _apply(
        self, dataframe: pd.DataFrame, config: CleaningConfig
    ) -> tuple[pd.DataFrame, int, str]:
        if not config.normalize_categories:
            return dataframe, 0, "Disabled by the user"

        changed = 0
        details: list[str] = []
        rules = {
            "gender": normalize_gender,
            "class": normalize_class,
            "section": normalize_section,
        }

        for column, normalizer in rules.items():
            if column not in dataframe.columns:
                continue
            series = dataframe[column]
            normalized = series.map(
                lambda value: value if is_missing(value) else (normalizer(value) or value)
            )
            differences = int(
                (
                    series.astype("string").fillna("")
                    != normalized.astype("string").fillna("")
                ).sum()
            )
            if differences:
                dataframe[column] = normalized
                changed += differences
                details.append(f"{column} ({differences})")

        summary = "Updated " + ", ".join(details) if details else "Categories already consistent"
        return dataframe, changed, summary[:300]
