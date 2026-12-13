"""DataFrame and download helpers."""

from __future__ import annotations

import pandas as pd
import streamlit as st


def show_table(
    dataframe: pd.DataFrame,
    *,
    height: int | str | None = None,
    key: str | None = None,
    column_config: dict | None = None,
) -> None:
    """Render a DataFrame full width, without the pandas index."""
    options: dict = {
        "width": "stretch",
        "hide_index": True,
        "key": key,
        "column_config": column_config,
    }
    if height is not None:
        options["height"] = height
    st.dataframe(dataframe, **options)


def csv_bytes(dataframe: pd.DataFrame) -> bytes:
    """Serialise a DataFrame to UTF-8 CSV bytes (Excel friendly)."""
    return dataframe.to_csv(index=False).encode("utf-8-sig")


def download_table(
    dataframe: pd.DataFrame,
    file_name: str,
    *,
    label: str = "Download table as CSV",
    key: str | None = None,
) -> None:
    """Offer a DataFrame as a CSV download."""
    if dataframe.empty:
        return
    st.download_button(
        label,
        data=csv_bytes(dataframe),
        file_name=file_name,
        mime="text/csv",
        icon=":material/download:",
        key=key,
        width="stretch",
    )
