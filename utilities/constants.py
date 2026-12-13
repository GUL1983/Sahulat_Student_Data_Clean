"""Application-wide constant values.

Keeping these in one module avoids magic strings spread across the code base
and makes the vocabulary of the app easy to change in a single place.
"""

from __future__ import annotations

APP_NAME = "Sahulat"
APP_SUBTITLE = "Student data cleaning studio"
APP_VERSION = "1.0.0"

# ---------------------------------------------------------------------------
# Pipeline stages
# ---------------------------------------------------------------------------
STAGE_EMPTY = "Empty"
STAGE_LOADED = "Loaded"
STAGE_ANALYZED = "Analyzed"
STAGE_CLEANED = "Cleaned"

STAGE_ORDER = (STAGE_EMPTY, STAGE_LOADED, STAGE_ANALYZED, STAGE_CLEANED)

# ---------------------------------------------------------------------------
# Issue severities
# ---------------------------------------------------------------------------
SEVERITY_ERROR = "Error"
SEVERITY_WARNING = "Warning"
SEVERITY_INFO = "Info"

SEVERITY_ORDER = (SEVERITY_ERROR, SEVERITY_WARNING, SEVERITY_INFO)

# ---------------------------------------------------------------------------
# Supported file formats
# ---------------------------------------------------------------------------
CSV_EXTENSIONS = (".csv", ".txt")
#: Legacy ``.xls`` is intentionally excluded: OpenPyXL only reads the modern
#: Office Open XML format (``.xlsx``/``.xlsm``).
EXCEL_EXTENSIONS = (".xlsx", ".xlsm")
SUPPORTED_EXTENSIONS = CSV_EXTENSIONS + EXCEL_EXTENSIONS

ENCODINGS = ("auto", "utf-8", "utf-8-sig", "cp1252", "latin-1")

# ---------------------------------------------------------------------------
# Export formats
# ---------------------------------------------------------------------------
EXPORT_CSV = "csv"
EXPORT_EXCEL = "xlsx"

# ---------------------------------------------------------------------------
# Units used by cleaning actions
# ---------------------------------------------------------------------------
UNIT_ROWS = "rows"
UNIT_CELLS = "cells"
UNIT_COLUMNS = "columns"
UNIT_CHANGES = "changes"
