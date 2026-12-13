"""Application facade.

``StudentDataApp`` is the object the presentation layer holds for the whole
session.  It wires the session dictionary to :class:`~utilities.state.AppState`
and exposes one controller, so a page never has to build domain objects itself.
"""

from __future__ import annotations

from collections.abc import MutableMapping
from typing import Any

from classes.app_controller import AppController
from classes.models.dataset_context import DatasetContext
from utilities.config import CONFIG, AppConfig
from utilities.constants import STAGE_EMPTY
from utilities.state import AppState


class StudentDataApp:
    """Own the controller for one user session."""

    def __init__(
        self,
        session: MutableMapping[str, Any],
        config: AppConfig = CONFIG,
    ) -> None:
        self._state = AppState(session)
        self._controller = AppController(self._state, config)

    @property
    def state(self) -> AppState:
        """Return the session state wrapper."""
        return self._state

    @property
    def controller(self) -> AppController:
        """Return the domain controller used by every page."""
        return self._controller

    @property
    def context(self) -> DatasetContext | None:
        """Return the active dataset, if any."""
        return self._state.context

    @property
    def stage(self) -> str:
        """Return the pipeline stage label shown in the sidebar."""
        return self._state.stage

    @property
    def has_data(self) -> bool:
        """Return ``True`` when a dataset has been loaded."""
        return self._state.context is not None

    @property
    def stage_is_empty(self) -> bool:
        """Return ``True`` before the first upload."""
        return self.stage == STAGE_EMPTY

    def reset(self) -> None:
        """Forget the dataset and all derived results."""
        self._controller.reset_all()
