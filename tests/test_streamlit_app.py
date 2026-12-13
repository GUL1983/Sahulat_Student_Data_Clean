"""Streamlit smoke tests.

These run the real ``app.py`` entrypoint in Streamlit's headless ``AppTest``
runtime, click through the main flow and assert that no page raises.  They are
slower than the unit tests, so they carry the ``ui`` marker.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

APP = Path(__file__).resolve().parents[1] / "app.py"


@pytest.mark.ui
def test_streamlit_end_to_end_flow() -> None:
    app = AppTest.from_file(APP, default_timeout=180)
    app.run()
    assert not app.exception
    assert any(item.value == "Dashboard" for item in app.subheader)

    # Upload the bundled sample dataset.
    app.switch_page("application/app_pages/upload.py")
    app.run()
    assert not app.exception
    load_sample = next(
        button for button in app.button if button.label == "Load sample dataset"
    )
    load_sample.click()
    app.run()
    assert not app.exception
    assert "sahulat_context" in app.session_state

    # Every workspace page renders without a traceback.
    for page in ("preview", "quality", "dashboard"):
        app.switch_page(f"application/app_pages/{page}.py")
        app.run()
        assert not app.exception, f"{page} page raised"

    metric_labels = {metric.label for metric in app.metric}
    assert {"Students", "Columns", "Quality score"} <= metric_labels

    # Apply the default cleaning options.
    app.switch_page("application/app_pages/cleaning.py")
    app.run()
    assert not app.exception
    apply_button = next(
        button for button in app.button if button.label == "Apply cleaning"
    )
    apply_button.click()
    app.run()
    assert not app.exception
    assert any("Cleaning finished" in item.value for item in app.success)

    # The report and export pages work with the cleaned data.
    for page in ("report", "export"):
        app.switch_page(f"application/app_pages/{page}.py")
        app.run()
        assert not app.exception, f"{page} page raised after cleaning"

    assert "sahulat_export_payload" in app.session_state
