"""Detect duplicate student records.

Three levels of duplication are reported:

1. **Exact duplicates** - every column is identical.
2. **Business-key duplicates** - the same ``student_id`` appears more than once
   with different data.
3. **Fuzzy duplicates** - different spellings of the same name (optional and
   always reviewed by a human before deletion).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from difflib import SequenceMatcher

import pandas as pd

from utilities.value_checks import is_missing, normalized_key

#: Column that identifies a student.
KEY_COLUMN = "student_id"

#: Similarity needed for two names to be considered the same person.
FUZZY_THRESHOLD = 0.90

#: Fuzzy matching is skipped above this many rows to keep the UI responsive.
FUZZY_ROW_LIMIT = 3000


@dataclass
class DuplicateFindings:
    """Summary of the duplicate detection pass."""

    exact_rows: int = 0
    key_rows: int = 0
    exact_groups: int = 0
    key_groups: int = 0
    key_column: str | None = None
    exact_mask: pd.Series = field(default_factory=lambda: pd.Series(dtype=bool))
    key_mask: pd.Series = field(default_factory=lambda: pd.Series(dtype=bool))
    fuzzy_groups: list[list[int]] = field(default_factory=list)
    fuzzy_checked: bool = False

    @property
    def total_rows(self) -> int:
        """Return the number of rows that are duplicates by either rule."""
        if self.exact_mask.empty and self.key_mask.empty:
            return 0
        mask = self.exact_mask.reindex(self.key_mask.index, fill_value=False)
        return int((mask | self.key_mask).sum())

    @property
    def groups(self) -> int:
        """Return the number of duplicated groups."""
        return self.exact_groups + self.key_groups


class DuplicateDetector:
    """Find duplicate rows using exact, key-based and fuzzy matching."""

    def detect(self, dataframe: pd.DataFrame, fuzzy: bool = False) -> DuplicateFindings:
        """Run the duplicate analysis on *dataframe*."""
        findings = DuplicateFindings()
        if dataframe.empty:
            return findings

        exact_mask = dataframe.duplicated(keep="first")
        findings.exact_mask = exact_mask
        findings.exact_rows = int(exact_mask.sum())
        findings.exact_groups = self._count_groups(dataframe[dataframe.duplicated(keep=False)])

        if KEY_COLUMN in dataframe.columns:
            findings.key_column = KEY_COLUMN
            valid_key = dataframe[KEY_COLUMN].map(lambda value: not is_missing(value))
            key_mask = dataframe.duplicated(subset=[KEY_COLUMN], keep="first") & valid_key
            findings.key_mask = key_mask
            findings.key_rows = int(key_mask.sum())
            findings.key_groups = self._count_groups(
                dataframe[dataframe.duplicated(subset=[KEY_COLUMN], keep=False) & valid_key]
            )

        if fuzzy and len(dataframe) <= FUZZY_ROW_LIMIT:
            findings.fuzzy_groups = self.find_fuzzy_groups(dataframe)
            findings.fuzzy_checked = True

        return findings

    @staticmethod
    def _count_groups(duplicated_rows: pd.DataFrame) -> int:
        """Return the number of distinct duplicate groups."""
        if duplicated_rows.empty:
            return 0
        return int(len(duplicated_rows.drop_duplicates()))

    def find_fuzzy_groups(
        self, dataframe: pd.DataFrame, column: str = "full_name"
    ) -> list[list[int]]:
        """Return groups of row indices whose names are nearly identical.

        This is intentionally conservative: results are only ever *reported*
        for a human to review, never deleted automatically.
        """
        if column not in dataframe.columns:
            return []

        buckets: dict[str, list[tuple[int, str]]] = {}
        for index, value in dataframe[column].items():
            key = normalized_key(value)
            if len(key) < 4:
                continue
            buckets.setdefault(key[:3], []).append((int(index), key))

        groups: list[list[int]] = []
        for entries in buckets.values():
            if len(entries) < 2:
                continue
            remaining = entries[:]
            while remaining:
                index, key = remaining.pop(0)
                matches = [index]
                for other_index, other_key in list(remaining):
                    if SequenceMatcher(None, key, other_key).ratio() >= FUZZY_THRESHOLD:
                        matches.append(other_index)
                        remaining.remove((other_index, other_key))
                if len(matches) > 1:
                    groups.append(sorted(matches))
        return groups
