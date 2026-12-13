"""Tests for the CSV and Excel exporters and the export factory."""

from __future__ import annotations

import io

import pandas as pd
import pytest
from openpyxl import load_workbook

from classes.export.csv_exporter import CSVExporter
from classes.export.excel_exporter import ExcelExporter
from classes.export.export_manager import ExportManager, ExportPayload
from utilities.exceptions import UnsupportedFormatError


def test_csv_exporter_roundtrip(clean_frame: pd.DataFrame) -> None:
    data = CSVExporter().export(clean_frame)
    decoded = pd.read_csv(io.BytesIO(data))
    assert list(decoded.columns) == list(clean_frame.columns)
    assert len(decoded) == len(clean_frame)
    assert data.startswith(b"\xef\xbb\xbf")  # UTF-8 BOM for Excel


def test_excel_exporter_creates_sheets(clean_frame: pd.DataFrame) -> None:
    summary = pd.DataFrame([{"Metric": "Rows", "Before": 3, "After": 2}])
    options = pd.DataFrame([{"Option": "Trim whitespace", "Value": "Yes"}])
    data = ExcelExporter().export(
        clean_frame, report=summary, options=options
    )

    workbook = load_workbook(io.BytesIO(data), read_only=True)
    try:
        assert workbook.sheetnames == ["Cleaned data", "Cleaning report", "Options"]
        sheet = workbook["Cleaned data"]
        header = [cell.value for cell in next(sheet.iter_rows(max_row=1))]
        assert header == list(clean_frame.columns)
    finally:
        workbook.close()


def test_export_manager_returns_payload(clean_frame: pd.DataFrame) -> None:
    payload = ExportManager().export(
        clean_frame, "xlsx", base_name="students_dirty.csv"
    )
    assert isinstance(payload, ExportPayload)
    assert payload.file_name == "students_dirty_cleaned.xlsx"
    assert payload.size > 0
    assert payload.mime.startswith("application/vnd.openxmlformats")


def test_export_manager_csv_payload(clean_frame: pd.DataFrame) -> None:
    payload = ExportManager().export(clean_frame, "csv", base_name="students.csv")
    assert payload.file_name.endswith("_cleaned.csv")
    assert payload.label == "CSV"


def test_export_manager_rejects_unknown_format(clean_frame: pd.DataFrame) -> None:
    with pytest.raises(UnsupportedFormatError):
        ExportManager().export(clean_frame, "pdf", base_name="students.csv")


def test_export_manager_formats() -> None:
    formats = ExportManager.formats()
    assert set(formats) == {"csv", "xlsx"}
