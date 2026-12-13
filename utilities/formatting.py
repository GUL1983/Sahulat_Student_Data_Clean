"""Formatting helpers used by the presentation layer."""

from __future__ import annotations

import math
from typing import Any


def format_int(value: Any) -> str:
    """Format a number with thousands separators, tolerating ``None``."""
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return "0"
    return f"{int(value):,}"


def format_pct(value: float | None, decimals: int = 1) -> str:
    """Format a 0-1 ratio as a percentage string."""
    if value is None:
        return "0.0%"
    return f"{value * 100:.{decimals}f}%"


def format_score(value: float | None) -> str:
    """Format a 0-100 score with one decimal place."""
    if value is None:
        return "0.0"
    return f"{value:.1f}"


def format_bytes(size: int | None) -> str:
    """Return a human readable file size."""
    if not size:
        return "0 B"
    units = ("B", "KB", "MB", "GB")
    exponent = min(int(math.log(size, 1024)) if size > 0 else 0, len(units) - 1)
    scaled = size / (1024**exponent)
    return f"{scaled:.1f} {units[exponent]}"


def truncate(text: Any, limit: int = 40) -> str:
    """Shorten a value for display inside a table cell."""
    if text is None:
        return ""
    value = str(text)
    if len(value) <= limit:
        return value
    return value[: limit - 1] + "…"
