"""Shared fixtures for the Sahulat test suite.

The fixtures deliberately build small, *messy* DataFrames so every cleaner and
validator has something real to work on.  They are plain pandas objects: the
test suite never imports Streamlit except in the dedicated UI smoke test.
"""

from __future__ import annotations

import io
from pathlib import Path

import pandas as pd
import pytest

from classes.app_controller import AppController
from classes.student_data_app import StudentDataApp
from utilities.state import AppState

ROOT = Path(__file__).resolve().parents[1]
SAMPLE_CSV = ROOT / "sample_data" / "students_dirty.csv"
SAMPLE_XLSX = ROOT / "sample_data" / "students_dirty.xlsx"


@pytest.fixture
def dirty_frame() -> pd.DataFrame:
    """A small student dataset containing every common data-entry mistake."""
    return pd.DataFrame(
        {
            "student_id": ["S001", "S002", "S002", "S004", "S005", "S006"],
            "full_name": [
                "  ayesha khan ",
                "Ali Raza",
                "Ali Raza",
                "sara ali",
                None,
                "bilal ahmed",
            ],
            "email": [
                "AYESHA@Example.com",
                "ali@example",
                "ali@example",
                "sara@example.com",
                "x@y.com",
                None,
            ],
            "age": ["15", 16, 16, 200, 14, "abc"],
            "phone": [
                "0300-1234567",
                "+92 300 7654321",
                "+92 300 7654321",
                "",
                "123",
                None,
            ],
            "class": [9, "9", "9", "Class 10", 11, 11],
            "section": ["a", "A", "A", "b", "B", "B"],
            "gender": ["M", "male", "male", "Female", "F", None],
            "marks": ["88%", 75, 75, 120, 50, 60],
            "attendance_pct": [90, 80, 80, 110, 70, 65],
            "enrollment_date": [
                "2020-01-15",
                "15/03/2021",
                "15/03/2021",
                "01-04-2019",
                "2022-13-40",
                "2023-05-01",
            ],
            "city": [
                " karachi ",
                "Lahore",
                "Lahore",
                "ISLAMABAD",
                "Multan",
                "Quetta",
            ],
        }
    )


@pytest.fixture
def clean_frame() -> pd.DataFrame:
    """An already tidy dataset (used for exporters and the analyzer)."""
    return pd.DataFrame(
        {
            "student_id": ["S001", "S002"],
            "full_name": ["Ayesha Khan", "Ali Raza"],
            "email": ["ayesha@example.com", "ali@example.com"],
            "age": [15, 16],
            "phone": ["+923001234567", "+923007654321"],
            "class": ["9", "10"],
            "section": ["A", "B"],
            "gender": ["Female", "Male"],
            "marks": [88.0, 75.0],
            "attendance_pct": [90.0, 80.0],
            "enrollment_date": pd.to_datetime(["2020-01-15", "2021-03-15"]),
            "city": ["Karachi", "Lahore"],
        }
    )


@pytest.fixture
def csv_bytes(dirty_frame: pd.DataFrame) -> bytes:
    """The dirty fixture serialised as UTF-8 CSV bytes."""
    return dirty_frame.to_csv(index=False).encode("utf-8")


@pytest.fixture
def xlsx_bytes(dirty_frame: pd.DataFrame) -> bytes:
    """The dirty fixture serialised as an in-memory Excel workbook."""
    buffer = io.BytesIO()
    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        dirty_frame.to_excel(writer, index=False, sheet_name="Students")
    return buffer.getvalue()


@pytest.fixture
def state() -> AppState:
    """A fresh session-state wrapper backed by a plain dict."""
    return AppState({})


@pytest.fixture
def controller(state: AppState) -> AppController:
    """A controller wired to empty session state."""
    return AppController(state)


@pytest.fixture
def app() -> StudentDataApp:
    """The session facade used by the Streamlit pages."""
    return StudentDataApp({})


@pytest.fixture
def sample_csv_path() -> Path:
    """Path to the bundled sample CSV, skipping the test if it is absent."""
    if not SAMPLE_CSV.exists():
        pytest.skip("Sample dataset is missing; run utilities.sample_data_generator")
    return SAMPLE_CSV
