"""Run every registered rule and aggregate the issues."""

from __future__ import annotations

from classes.models.validation_issue import ValidationResult
from classes.validation.base_rule import BaseRule
from classes.validation.rules.age_rule import AgeRule
from classes.validation.rules.category_rule import CategoryRule
from classes.validation.rules.date_rule import DateRule
from classes.validation.rules.email_rule import EmailRule
from classes.validation.rules.marks_rule import MarksRule
from classes.validation.rules.name_rule import NameRule
from classes.validation.rules.phone_rule import PhoneRule
from classes.validation.rules.required_field_rule import RequiredFieldRule
from classes.validation.rules.student_id_rule import StudentIdRule
from utilities.config import CONFIG, AppConfig
from utilities.logger import get_logger

logger = get_logger(__name__)


class ValidationEngine:
    """Apply a list of rules to a DataFrame.

    The engine treats every rule the same way (polymorphism): adding a new rule
    means appending one object to the list, not editing this class.
    """

    def __init__(
        self,
        rules: list[BaseRule] | None = None,
        config: AppConfig = CONFIG,
    ) -> None:
        self._config = config
        self._rules = list(rules) if rules is not None else self.default_rules(config)

    @property
    def rules(self) -> list[BaseRule]:
        """Return the registered rules."""
        return list(self._rules)

    def register(self, rule: BaseRule) -> None:
        """Add a rule to the engine."""
        self._rules.append(rule)

    @staticmethod
    def default_rules(config: AppConfig = CONFIG) -> list[BaseRule]:
        """Return the standard student validation rule set."""
        return [
            RequiredFieldRule(config=config),
            StudentIdRule(config=config),
            NameRule(config=config),
            EmailRule(config=config),
            AgeRule(config=config),
            PhoneRule(config=config),
            MarksRule(config=config),
            DateRule(config=config),
            CategoryRule(
                "gender",
                allowed=("Male", "Female", "Other"),
                config=config,
            ),
        ]

    def run(self, dataframe) -> ValidationResult:
        """Validate *dataframe* and return the aggregated result."""
        issues = []
        targets: set[str] = set()
        rules_run = 0

        for rule in self._rules:
            if not rule.applies_to(dataframe):
                continue
            rules_run += 1
            targets.update(rule.target_columns(dataframe))
            issues.extend(rule.validate(dataframe))

        checked_cells = 0
        if targets:
            checked_cells = int(dataframe[list(targets)].notna().sum().sum())

        result = ValidationResult(
            issues=issues,
            checked_cells=checked_cells,
            rules_run=rules_run,
        )
        logger.info(
            "Validation finished: %s issues across %s checked cells",
            result.total,
            checked_cells,
        )
        return result
