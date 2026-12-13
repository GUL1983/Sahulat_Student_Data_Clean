"""Validate categorical columns against an allowed vocabulary."""

from __future__ import annotations

from classes.validation.base_rule import BaseRule
from utilities.constants import SEVERITY_WARNING
from utilities.value_checks import collapse_whitespace


class CategoryRule(BaseRule):
    """Check that a value belongs to a fixed vocabulary."""

    code = "category"
    label = "Category"
    severity = SEVERITY_WARNING

    def __init__(
        self,
        column: str | None = None,
        allowed: tuple[str, ...] = (),
        **kwargs: object,
    ) -> None:
        super().__init__(column=column, **kwargs)  # type: ignore[arg-type]
        self._allowed = tuple(allowed)
        self.label = f"{str(column).replace('_', ' ').title()}" if column else "Category"

    def check(self, value: object) -> str | None:
        """Return a message when the value is outside the vocabulary."""
        text = collapse_whitespace(value)
        if not isinstance(text, str) or not text:
            return None
        allowed_lower = {item.lower() for item in self._allowed}
        if text.lower() in allowed_lower:
            return None
        if text.upper() in {"M", "F"}:
            return "Use 'Male' or 'Female' instead of abbreviations"
        options = ", ".join(self._allowed) if self._allowed else "the allowed list"
        return f"'{text}' is not one of: {options}"
