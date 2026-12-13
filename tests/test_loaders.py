"""Tests for the file loaders, the factory and the schema mapper."""

from __future__ import annotations

import pandas as pd
import pytest

from classes.loaders.csv_loader import CSVLoader
from classes.loaders.excel_loader import ExcelLoader
from classes.loaders.loader_factory import LoaderFactory
from classes.loaders.schema_mapper import SchemaMapper
from utilities.exceptions import (
    DataLoadError,
    EmptyDatasetError,
    UnsupportedFormatError,
)
from utilities.file_utils import (
    excel_sheet_names,
    file_extension,
    is_excel_file,
    is_supported_file,
    safe_filename,
    validate_extension,
)


def test_factory_selects_csv_loader() -> None:
    assert isinstance(LoaderFactory.create("students.csv"), CSVLoader)


def test_factory_selects_excel_loader() -> None:
    assert isinstance(LoaderFactory.create("students.XLSX"), ExcelLoader)


def test_factory_rejects_unknown_extension() -> None:
    with pytest.raises(UnsupportedFormatError):
        LoaderFactory.create("students.pdf")


def test_factory_supported_extensions() -> None:
    extensions = LoaderFactory.supported_extensions()
    assert ".csv" in extensions
    assert ".xlsx" in extensions
    assert ".pdf" not in extensions


def test_csv_loader_reads_bytes(csv_bytes: bytes, dirty_frame: pd.DataFrame) -> None:
    loaded = CSVLoader().load(csv_bytes, file_name="students.csv")
    assert loaded.shape == dirty_frame.shape
    assert list(loaded.columns) == list(dirty_frame.columns)


def test_csv_loader_strips_headers_and_bom() -> None:
    raw = "\ufeff Student ID , Student Name \nS001, Ali Raza\n".encode("utf-8")
    loaded = CSVLoader().load(raw, file_name="students.csv")
    assert list(loaded.columns) == ["Student ID", "Student Name"]


def test_loader_rejects_empty_bytes() -> None:
    with pytest.raises(EmptyDatasetError):
        CSVLoader().load(b"", file_name="empty.csv")


def test_loader_rejects_header_only_file() -> None:
    with pytest.raises(EmptyDatasetError):
        CSVLoader().load(b"student_id,full_name\n", file_name="hollow.csv")


def test_excel_loader_roundtrip(xlsx_bytes: bytes, dirty_frame: pd.DataFrame) -> None:
    loaded = ExcelLoader().load(xlsx_bytes, file_name="students.xlsx")
    assert loaded.shape == dirty_frame.shape


def test_excel_sheet_helpers(xlsx_bytes: bytes) -> None:
    assert excel_sheet_names(xlsx_bytes) == ["Students"]
    assert is_excel_file("students.xlsx")
    assert not is_excel_file("students.csv")
    assert is_supported_file("students.CSV")


def test_excel_loader_reports_missing_sheet(xlsx_bytes: bytes) -> None:
    with pytest.raises(DataLoadError):
        ExcelLoader().load(xlsx_bytes, file_name="students.xlsx", sheet_name="Nope")


def test_file_helpers() -> None:
    assert file_extension("Report.Final.XLSX") == ".xlsx"
    assert validate_extension("students.xlsx") == ".xlsx"
    assert safe_filename("my school report.xlsx", ".csv") == "my_school_report_cleaned.csv"
    with pytest.raises(UnsupportedFormatError):
        validate_extension("students.pdf")


def test_schema_mapper_maps_real_world_headers() -> None:
    raw = pd.DataFrame(
        {
            " Student ID ": ["S001"],
            " Student Name ": ["Ali Raza"],
            "Email Address": ["ali@example.com"],
            "Mobile No": ["03001234567"],
            "Marks": ["88"],
            "Notes": ["keep me"],
        }
    )
    mapped, schema = SchemaMapper().map(raw)

    assert "student_id" in mapped.columns
    assert "full_name" in mapped.columns
    assert "email" in mapped.columns
    assert "phone" in mapped.columns
    assert "marks" in mapped.columns
    assert "Notes" in mapped.columns
    assert schema.mapping["Student ID"] == "student_id"
    assert "Notes" in schema.unmapped
    assert schema.missing_required == []


def test_schema_mapper_reports_missing_required_columns() -> None:
    raw = pd.DataFrame({"Notes": ["nothing useful"]})
    _, schema = SchemaMapper().map(raw)
    assert set(schema.missing_required) == {"student_id", "full_name"}


def test_schema_mapper_respects_manual_overrides() -> None:
    raw = pd.DataFrame({"Label": ["Karachi"], "Code": ["S001"], "Who": ["Ali"]})
    mapped, schema = SchemaMapper().map(
        raw,
        overrides={"Label": "city", "Code": "student_id", "Who": "full_name"},
    )
    assert list(mapped.columns) == ["city", "student_id", "full_name"]
    assert schema.missing_required == []


def test_schema_mapper_can_drop_a_column() -> None:
    raw = pd.DataFrame({"student_id": ["S001"], "full_name": ["Ali"], "Junk": ["x"]})
    mapped, schema = SchemaMapper().map(raw, overrides={"Junk": None})
    assert "Junk" in mapped.columns
    assert "Junk" in schema.unmapped
