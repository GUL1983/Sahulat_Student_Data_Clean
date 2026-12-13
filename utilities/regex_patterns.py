"""Compiled regular expressions used for validation and normalisation."""

from __future__ import annotations

import re

#: A pragmatic e-mail pattern: local part, single @, domain and 2+ char TLD.
EMAIL_PATTERN = re.compile(
    r"^[A-Za-z0-9!#$%&'*+/=?^_`{|}~-]+"
    r"(?:\.[A-Za-z0-9!#$%&'*+/=?^_`{|}~-]+)*"
    r"@[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?"
    r"(?:\.[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?)+$"
)

#: Student names: letters, spaces, dots, apostrophes and hyphens only.
NAME_PATTERN = re.compile(r"^[A-Za-z][A-Za-z .'\-]{1,59}$")

#: Student identifiers: letters, digits, underscore and hyphen.
STUDENT_ID_PATTERN = re.compile(r"^[A-Za-z0-9_\-]{3,20}$")

#: Characters that are not part of a phone number.
NON_PHONE_CHARS = re.compile(r"[^0-9+]")

#: Any run of whitespace (including non-breaking spaces).
WHITESPACE = re.compile(r"\s+")

#: Non-breaking and other exotic spaces.
EXOTIC_SPACES = re.compile(r"[\u00a0\u2007\u202f]")

#: First numeric token inside a free-text cell (``"15 years"`` -> ``15``).
NUMBER_TOKEN = re.compile(r"[-+]?\d+(?:\.\d+)?")

#: Roman numerals used by class names (``"X"`` -> ``10``).
ROMAN_NUMERALS = {
    "I": 1,
    "II": 2,
    "III": 3,
    "IV": 4,
    "V": 5,
    "VI": 6,
    "VII": 7,
    "VIII": 8,
    "IX": 9,
    "X": 10,
    "XI": 11,
    "XII": 12,
}
