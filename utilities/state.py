"""Session state wrapper.

``AppState`` hides the raw ``st.session_state`` dictionary behind a small,
typed API.  It accepts any mutable mapping, which keeps the domain layer free
of a Streamlit import and lets the tests use a plain ``dict``.
"""

from __future__ import annotations

from collections.abc import MutableMapping
from typing import Any

from classes.models.dataset_context import DatasetContext
from utilities.constants import (
    STAGE_ANALYZED,
    STAGE_CLEANED,
    STAGE_EMPTY,
    STAGE_LOADED,
)

_CONTEXT_KEY = "sahulat_context"
_MESSAGE_KEY = "sahulat_message"
_UPLOAD_KEY = "sahulat_upload"


class AppState:
    """Typed facade over the per-session storage dictionary."""

    def __init__(self, session: MutableMapping[str, Any]) -> None:
        self._session = session

    # -- dataset ---------------------------------------------------------
    @property
    def context(self) -> DatasetContext | None:
        """Return the active dataset context, if one has been loaded."""
        return self._session.get(_CONTEXT_KEY)

    @context.setter
    def context(self, value: DatasetContext | None) -> None:
        if value is None:
            self._session.pop(_CONTEXT_KEY, None)
        else:
            self._session[_CONTEXT_KEY] = value

    def has_context(self) -> bool:
        """Return ``True`` when a dataset is loaded."""
        return self.context is not None

    @property
    def stage(self) -> str:
        """Return the current pipeline stage."""
        context = self.context
        if context is None:
            return STAGE_EMPTY
        if context.cleaned_at is not None:
            return STAGE_CLEANED
        if context.quality_before is not None:
            return STAGE_ANALYZED
        return STAGE_LOADED

    # -- transient upload -------------------------------------------------
    @property
    def upload(self) -> dict[str, Any] | None:
        """Return the staged upload (bytes, name) waiting to be loaded."""
        return self._session.get(_UPLOAD_KEY)

    @upload.setter
    def upload(self, value: dict[str, Any] | None) -> None:
        if value is None:
            self._session.pop(_UPLOAD_KEY, None)
        else:
            self._session[_UPLOAD_KEY] = value

    # -- flash message ----------------------------------------------------
    @property
    def message(self) -> str | None:
        """Return and clear the one-shot success message."""
        return self._session.pop(_MESSAGE_KEY, None)

    @message.setter
    def message(self, value: str | None) -> None:
        if value is None:
            self._session.pop(_MESSAGE_KEY, None)
        else:
            self._session[_MESSAGE_KEY] = value

    def reset(self) -> None:
        """Remove every key owned by the application."""
        for key in (_CONTEXT_KEY, _MESSAGE_KEY, _UPLOAD_KEY):
            self._session.pop(key, None)
