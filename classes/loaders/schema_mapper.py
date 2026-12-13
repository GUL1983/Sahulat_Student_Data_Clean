"""Map messy real-world headers onto the canonical student schema."""

from __future__ import annotations

import difflib
from dataclasses import dataclass, field

import pandas as pd

from classes.models.student_schema import StudentSchema
from utilities.column_aliases import normalize_header
from utilities.logger import get_logger

logger = get_logger(__name__)

#: Similarity above which an unknown header is accepted as a fuzzy match.
FUZZY_CUTOFF = 0.88


@dataclass
class SchemaMap:
    """The result of matching raw headers to canonical columns."""

    mapping: dict[str, str] = field(default_factory=dict)
    """raw header -> canonical column name"""

    unmapped: list[str] = field(default_factory=list)
    """headers kept as-is because no canonical column matched"""

    missing_required: list[str] = field(default_factory=list)
    """required canonical columns that are still absent"""

    confidence: dict[str, float] = field(default_factory=dict)
    """raw header -> match confidence (0-1)"""

    @property
    def matched_count(self) -> int:
        """Return how many raw headers were mapped."""
        return len(self.mapping)

    def to_frame(self) -> pd.DataFrame:
        """Return the mapping as a display DataFrame."""
        rows = [
            {
                "Source column": raw,
                "Mapped to": canonical,
                "Confidence": f"{self.confidence.get(raw, 0.0) * 100:.0f}%",
            }
            for raw, canonical in self.mapping.items()
        ]
        for raw in self.unmapped:
            rows.append(
                {"Source column": raw, "Mapped to": "— kept as is —", "Confidence": "—"}
            )
        return pd.DataFrame(rows)


class SchemaMapper:
    """Rename raw columns to canonical names, keeping unknown columns intact."""

    def __init__(self, cutoff: float = FUZZY_CUTOFF) -> None:
        self._cutoff = cutoff

    def map(
        self,
        dataframe: pd.DataFrame,
        overrides: dict[str, str | None] | None = None,
    ) -> tuple[pd.DataFrame, SchemaMap]:
        """Return a renamed copy of *dataframe* plus the mapping details.

        Args:
            dataframe: the freshly loaded data.
            overrides: optional ``{raw_header: canonical_name or None}`` map
                produced by the manual mapping UI. ``None`` means "ignore this
                column" and keeps its raw name.
        """
        overrides = overrides or {}
        schema = SchemaMap()
        rename: dict[str, str] = {}
        used_targets: set[str] = set()

        for raw in dataframe.columns:
            raw_name = str(raw).strip()
            target, confidence = self._resolve(raw_name, overrides)

            if target is None or target in used_targets:
                if raw_name not in StudentSchema.names():
                    schema.unmapped.append(raw_name)
                continue

            rename[raw] = target
            schema.mapping[raw_name] = target
            schema.confidence[raw_name] = confidence
            used_targets.add(target)

        mapped = dataframe.rename(columns=rename)
        # Collapse duplicate names created by stripping whitespace.
        mapped = mapped.loc[:, ~mapped.columns.duplicated()]
        mapped.columns = [str(column).strip() for column in mapped.columns]

        schema.missing_required = StudentSchema.missing_required(mapped.columns)
        logger.info(
            "Schema mapping matched %s of %s columns",
            schema.matched_count,
            len(dataframe.columns),
        )
        return mapped, schema

    # -- internals -------------------------------------------------------
    def _resolve(
        self, raw_name: str, overrides: dict[str, str | None]
    ) -> tuple[str | None, float]:
        """Resolve one header to ``(canonical_name, confidence)``."""
        if raw_name in overrides:
            override = overrides[raw_name]
            if override in (None, "", "— keep as is —"):
                return None, 0.0
            return override, 1.0

        exact = StudentSchema.resolve(raw_name)
        if exact:
            return exact, 1.0

        fuzzy = self._fuzzy_match(raw_name)
        if fuzzy:
            return fuzzy, 0.85
        return None, 0.0

    def _fuzzy_match(self, raw_name: str) -> str | None:
        """Return the closest canonical column name above the cutoff."""
        key = normalize_header(raw_name)
        if not key:
            return None
        candidates = {
            normalize_header(spec.name): spec.name for spec in StudentSchema.specs()
        }
        for alias_spec in StudentSchema.specs():
            for alias in alias_spec.aliases:
                candidates.setdefault(normalize_header(alias), alias_spec.name)

        match = difflib.get_close_matches(key, list(candidates), n=1, cutoff=self._cutoff)
        if not match:
            return None
        return candidates[match[0]]
