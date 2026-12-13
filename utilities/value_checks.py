"""Small, dependency-light helpers for inspecting and coercing cell values.

These functions are shared by the validation rules and the cleaning classes so
that "what counts as missing" or "how a number is parsed" is defined exactly
once.
"""

from __future__ import annotations

import math
import warnings
from datetime import date, datetime
from typing import Any

import pandas as pd

from utilities.regex_patterns import (
    EMAIL_PATTERN,
    EXOTIC_SPACES,
    NON_PHONE_CHARS,
    NUMBER_TOKEN,
    WHITESPACE,
)

#: Textual values that mean "no value".  Note that the fill constant
#: ``"Unknown"`` is deliberately *not* listed here, otherwise freshly filled
#: cells would immediately count as missing again.
MISSING_TOKENS = frozenset({"", "na", "n/a", "nan", "none", "null", "-", "--", "nil", "?"})

#: Characters stripped from numeric text before parsing.
_NUMERIC_NOISE = str.maketrans("", "", ", %$€£")


def is_missing(value: Any) -> bool:
    """Return ``True`` for ``None``, NaN/NaT and common placeholder tokens."""
    if value is None:
        return True
    if isinstance(value, float) and math.isnan(value):
        return True
    if isinstance(value, str):
        return value.strip().lower() in MISSING_TOKENS
    try:
        result = pd.isna(value)
    except (TypeError, ValueError):
        return False
    if isinstance(result, bool):
        return result
    try:
        return bool(result)
    except (TypeError, ValueError):
        # ``pd.isna`` returned an array (e.g. for a list); not a scalar.
        return False


def collapse_whitespace(value: Any) -> Any:
    """Trim a string and collapse internal runs of whitespace to one space."""
    if not isinstance(value, str):
        return value
    text = EXOTIC_SPACES.sub(" ", value)
    return WHITESPACE.sub(" ", text).strip()


def to_number(value: Any) -> float | None:
    """Parse a numeric value out of free text.

    ``"88%"``, ``" 1,240 "`` and ``"15 years"`` all yield numbers.  Text
    without a numeric token (``"A+"``) yields ``None``.
    """
    if is_missing(value):
        return None
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return float(value)
    text = str(value).strip().translate(_NUMERIC_NOISE)
    match = NUMBER_TOKEN.search(text)
    if match is None:
        return None
    try:
        return float(match.group())
    except ValueError:
        return None


def to_integer(value: Any) -> int | None:
    """Parse an integer out of free text, returning ``None`` when impossible."""
    number = to_number(value)
    if number is None:
        return None
    if number != number:  # NaN guard
        return None
    return int(round(number))


def digits_only(value: Any) -> str:
    """Return only the digits of a phone-like value."""
    if is_missing(value):
        return ""
    return NON_PHONE_CHARS.sub("", str(value))


def is_valid_email(value: Any) -> bool:
    """Return ``True`` when *value* looks like a valid e-mail address."""
    if is_missing(value):
        return False
    text = str(value).strip()
    if " " in text or text.count("@") != 1:
        return False
    return bool(EMAIL_PATTERN.match(text))


def normalize_email(value: Any) -> Any:
    """Lower-case and trim an e-mail address, preserving missing values."""
    if is_missing(value):
        return value
    return str(value).strip().lower()


def normalize_phone(value: Any, country_code: str = "+92") -> str | None:
    """Normalise a phone number to a ``+<country><number>`` string.

    Returns ``None`` when the value does not contain enough digits to be a
    plausible phone number.
    """
    if is_missing(value):
        return None
    raw = str(value).strip()
    digits = NON_PHONE_CHARS.sub("", raw).replace("+", "")
    if not digits:
        return None

    if digits.startswith("00"):
        digits = digits[2:]
    if digits.startswith(country_code.lstrip("+")):
        remainder = digits[len(country_code.lstrip("+")) :]
        if len(remainder) >= 9:
            return f"{country_code}{remainder}"
    if digits.startswith("0") and len(digits) >= 10:
        digits = digits[1:]
    if len(digits) < 9 or len(digits) > 15:
        return None
    return f"{country_code}{digits}"


def phone_is_valid(value: Any) -> bool:
    """Return ``True`` when a phone value normalises to a plausible number."""
    return normalize_phone(value) is not None


def title_case_name(value: Any) -> Any:
    """Title-case a person name while keeping apostrophes sensible."""
    if not isinstance(value, str):
        return value
    cleaned = collapse_whitespace(value)
    return " ".join(part.capitalize() for part in cleaned.split(" "))


def normalized_key(value: Any) -> str:
    """Return a lower-case, whitespace-free key used for fuzzy comparison."""
    if is_missing(value):
        return ""
    return WHITESPACE.sub("", str(value).strip().lower())


def parse_date(value: Any) -> pd.Timestamp | None:
    """Parse a single date value, tolerating the formats found in school files.

    Returns ``None`` when the value cannot be understood.  Both ``DD/MM/YYYY``
    and ``MM/DD/YYYY`` are accepted; the unambiguous ISO format wins.
    """
    if is_missing(value):
        return None
    if isinstance(value, (pd.Timestamp, datetime, date)):
        return pd.Timestamp(value)

    text = str(value).strip()
    for dayfirst in (False, True):
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", UserWarning)
            try:
                parsed = pd.to_datetime(
                    text, errors="coerce", dayfirst=dayfirst, format="mixed"
                )
            except (TypeError, ValueError):
                continue
        if not pd.isna(parsed):
            return pd.Timestamp(parsed)
    return None
