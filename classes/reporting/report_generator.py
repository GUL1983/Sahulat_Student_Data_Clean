"""Render a :class:`CleaningReport` as Markdown, HTML or JSON."""

from __future__ import annotations

import json
from datetime import datetime, timezone

import pandas as pd

from classes.models.cleaning_report import CleaningReport


class ReportGenerator:
    """Turn the cleaning report into a downloadable document."""

    def to_markdown(self, report: CleaningReport) -> str:
        """Return a Markdown document describing the cleaning run."""
        generated = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
        lines = [
            "# Sahulat cleaning report",
            "",
            f"**Dataset:** {report.dataset_name}  ",
            f"**Generated:** {generated}  ",
            f"**Duration:** {report.duration_seconds:.2f} seconds  ",
            f"**Total changes:** {report.total_changes:,}",
            "",
            "## Summary",
            "",
        ]

        if report.comparison:
            lines.append(_markdown_table(report.comparison.summary_frame()))
            lines.extend(["", "## Column changes", ""])
            lines.append(_markdown_table(report.comparison.column_frame()))
        else:
            lines.append("_No before/after comparison available._")

        lines.extend(["", "## Cleaning steps", ""])
        lines.append(_markdown_table(report.actions_frame()))

        lines.extend(["", "## Options used", ""])
        lines.append(_markdown_table(report.config_frame()))

        if report.notes:
            lines.extend(["", "## Notes", ""])
            lines.extend(f"- {note}" for note in report.notes)

        lines.append("")
        return "\n".join(lines)

    def to_html(self, report: CleaningReport) -> str:
        """Return a standalone HTML document."""
        generated = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
        summary = (
            report.comparison.summary_frame()
            if report.comparison
            else pd.DataFrame()
        )
        columns = (
            report.comparison.column_frame()
            if report.comparison
            else pd.DataFrame()
        )
        notes = "".join(f"<li>{note}</li>" for note in report.notes) or "<li>None</li>"
        summary_html = (
            summary.to_html(index=False, border=0)
            if not summary.empty
            else "<p>No comparison available.</p>"
        )
        columns_html = (
            columns.to_html(index=False, border=0)
            if not columns.empty
            else "<p>No column changes.</p>"
        )

        return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Sahulat cleaning report</title>
<style>
  body {{ font-family: system-ui, -apple-system, "Segoe UI", sans-serif;
         margin: 40px auto; max-width: 960px; color: #111827; }}
  h1 {{ color: #4f46e5; }}
  table {{ border-collapse: collapse; width: 100%; margin: 12px 0 28px; }}
  th {{ background: #4f46e5; color: #fff; text-align: left; padding: 8px 10px; }}
  td {{ border-bottom: 1px solid #e2e8f0; padding: 8px 10px; }}
  .meta {{ color: #475569; }}
</style>
</head>
<body>
  <h1>Sahulat cleaning report</h1>
  <p class="meta">Dataset: <strong>{report.dataset_name}</strong><br>
  Generated: {generated}<br>
  Duration: {report.duration_seconds:.2f} seconds<br>
  Total changes: {report.total_changes:,}</p>
  <h2>Summary</h2>
  {summary_html}
  <h2>Column changes</h2>
  {columns_html}
  <h2>Cleaning steps</h2>
  {report.actions_frame().to_html(index=False, border=0)}
  <h2>Options used</h2>
  {report.config_frame().to_html(index=False, border=0)}
  <h2>Notes</h2>
  <ul>{notes}</ul>
</body>
</html>"""

    def to_json(self, report: CleaningReport) -> str:
        """Return a machine readable JSON document."""
        payload = {
            "dataset": report.dataset_name,
            "started_at": report.started_at.isoformat(),
            "finished_at": report.finished_at.isoformat(),
            "duration_seconds": round(report.duration_seconds, 3),
            "total_changes": report.total_changes,
            "options": report.config_summary,
            "notes": report.notes,
            "actions": [action.to_dict() for action in report.actions],
        }
        if report.comparison:
            payload["comparison"] = {
                "rows": [report.comparison.rows_before, report.comparison.rows_after],
                "missing": [
                    report.comparison.missing_before,
                    report.comparison.missing_after,
                ],
                "duplicates": [
                    report.comparison.duplicates_before,
                    report.comparison.duplicates_after,
                ],
                "invalid": [
                    report.comparison.invalid_before,
                    report.comparison.invalid_after,
                ],
                "score": [report.comparison.score_before, report.comparison.score_after],
            }
        return json.dumps(payload, indent=2, ensure_ascii=False)


def _markdown_table(dataframe: pd.DataFrame) -> str:
    """Render a DataFrame as a GitHub-flavoured Markdown table."""
    if dataframe is None or dataframe.empty:
        return "_No data_"

    columns = [str(column) for column in dataframe.columns]
    header = "| " + " | ".join(columns) + " |"
    divider = "|" + "|".join(["---"] * len(columns)) + "|"
    rows = [header, divider]
    for record in dataframe.itertuples(index=False):
        cells = [
            str(value).replace("|", "\\|").replace("\n", " ") for value in record
        ]
        rows.append("| " + " | ".join(cells) + " |")
    return "\n".join(rows)
