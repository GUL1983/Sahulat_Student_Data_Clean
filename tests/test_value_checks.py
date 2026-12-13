"""Unit tests for the shared value-inspection helpers."""

from __future__ import annotations

import math

import pandas as pd
import pytest

from utilities.value_checks import (
    collapse_whitespace,
    is_missing,
    is_valid_email,
    normalize_phone,
    parse_date,
    title_case_name,
    to_integer,
    to_number,
)


@pytest.mark.parametrize(
    "value",
    [None, math.nan, "", "   ", "N/A", "null", "-", "--", "?", "none"],
)
def test_is_missing_true(value: object) -> None:
    assert is_missing(value) is True


@pytest.mark.parametrize("value", [0, 0.0, "Unknown", "Ali", "N/A not", False])
def test_is_missing_false(value: object) -> None:
    assert is_missing(value) is False


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("88%", 88.0),
        (" 1,240 ", 1240.0),
        ("15 years", 15.0),
        ("$1,200.50", 1200.50),
        (75, 75.0),
        ("A+", None),
        (None, None),
    ],
)
def test_to_number(value: object, expected: float | None) -> None:
    result = to_number(value)
    if expected is None:
        assert result is None
    else:
        assert result == pytest.approx(expected)


def test_to_integer_rounds() -> None:
    assert to_integer("15.6") == 16
    assert to_integer("not a number") is None


def test_collapse_whitespace() -> None:
    assert collapse_whitespace("  ayesha \u00a0  khan ") == "ayesha khan"
    assert collapse_whitespace(12) == 12


def test_title_case_name() -> None:
    assert title_case_name("  ayesha   KHAN ") == "Ayesha Khan"
    assert title_case_name(None) is None


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("ayesha@example.com", True),
        ("AYESHA@EXAMPLE.COM", True),
        ("ali@example", False),
        ("two@@at.com", False),
        ("a b@c.com", False),
        ("", False),
        (None, False),
    ],
)
def test_is_valid_email(value: object, expected: bool) -> None:
    assert is_valid_email(value) is expected


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("0300-1234567", "+923001234567"),
        ("+92 300 7654321", "+923007654321"),
        ("00923007654321", "+923007654321"),
        ("123", None),
        ("", None),
        (None, None),
    ],
)
def test_normalize_phone(value: object, expected: str | None) -> None:
    assert normalize_phone(value) == expected


def test_parse_date_handles_common_formats() -> None:
    assert parse_date("2020-01-15") == pd.Timestamp("2020-01-15")
    assert parse_date("15/03/2021") == pd.Timestamp("2021-03-15")
    assert parse_date("not a date") is None
    assert parse_date(None) is None
