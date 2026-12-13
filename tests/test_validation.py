"""Tests for the validation rules and the engine that runs them."""

from __future__ import annotations

import pandas as pd

from classes.models.validation_issue import ValidationResult
from classes.validation.rules.age_rule import AgeRule
from classes.validation.rules.category_rule import CategoryRule
from classes.validation.rules.email_rule import EmailRule
from classes.validation.rules.marks_rule import MarksRule
from classes.validation.rules.phone_rule import PhoneRule
from classes.validation.rules.required_field_rule import RequiredFieldRule
from classes.validation.rules.student_id_rule import StudentIdRule
from classes.validation.validation_engine import ValidationEngine
from utilities.constants import SEVERITY_ERROR


def test_email_rule_accepts_valid_address() -> None:
    assert EmailRule().check("ayesha@example.com") is None


def test_email_rule_explains_problems() -> None:
    rule = EmailRule()
    assert rule.check("ali@example") is not None
    assert rule.check("two@@at.com") is not None
    assert rule.check("no-at-sign.com") is not None


def test_age_rule_bounds() -> None:
    rule = AgeRule()
    assert rule.check("15") is None
    assert rule.check(15) is None
    assert rule.check("200") is not None
    assert rule.check("abc") is not None
    assert rule.check("15.5") is not None


def test_marks_rule_bounds() -> None:
    rule = MarksRule()
    assert rule.check("88%") is None
    assert rule.check(120) is not None
    assert rule.check("A+") is not None


def test_phone_rule() -> None:
    rule = PhoneRule()
    assert rule.check("0300-1234567") is None
    assert rule.check("123") is not None
    assert rule.check("call me") is not None


def test_category_rule_rejects_unknown_gender() -> None:
    rule = CategoryRule("gender", allowed=("Male", "Female", "Other"))
    assert rule.check("Male") is None
    assert rule.check("M") is not None


def test_student_id_rule_format_and_duplicates() -> None:
    frame = pd.DataFrame({"student_id": ["S001", "S001", "has spaces"]})
    issues = StudentIdRule().validate(frame)
    assert any(issue.label == "Duplicate student ID" for issue in issues)
    assert any("3-20" in issue.message for issue in issues)


def test_required_field_rule_flags_empty_identity() -> None:
    frame = pd.DataFrame({"student_id": ["S001", None], "full_name": ["Ali", ""]})
    issues = RequiredFieldRule().validate(frame)
    assert len(issues) == 2
    assert {issue.column for issue in issues} == {"student_id", "full_name"}


def test_engine_runs_all_applicable_rules(dirty_frame: pd.DataFrame) -> None:
    result = ValidationEngine().run(dirty_frame)
    assert isinstance(result, ValidationResult)
    assert result.total > 0
    assert result.error_count > 0
    assert result.rules_run > 0
    assert result.checked_cells > 0


def test_engine_skips_rules_without_their_column() -> None:
    frame = pd.DataFrame({"student_id": ["S001"], "full_name": ["Ali"]})
    result = ValidationEngine().run(frame)
    assert result.error_count == 0


def test_result_filtering_and_grouping(dirty_frame: pd.DataFrame) -> None:
    result = ValidationEngine().run(dirty_frame)
    errors = result.filtered(severity=SEVERITY_ERROR)
    assert errors.total == result.error_count
    assert errors.by_severity()[SEVERITY_ERROR] == result.error_count
    assert result.by_rule().shape[1] == 2
    assert result.to_frame().shape[0] == result.total


def test_student_id_issue_rows_are_one_based() -> None:
    frame = pd.DataFrame({"student_id": ["S001", "bad id with spaces"]})
    issues = StudentIdRule().validate(frame)
    assert issues[0].row == 2
