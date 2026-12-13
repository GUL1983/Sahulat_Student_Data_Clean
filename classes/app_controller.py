"""Framework-free use cases that the Streamlit pages call.

``AppController`` is the only class the UI talks to.  It owns the domain
objects (loaders, analyzer, validator, pipeline, exporter) and reads/writes the
session through :class:`AppState`.  Because it never imports Streamlit it can
be tested with a plain dictionary.
"""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from classes.analysis.data_analyzer import DataAnalyzer
from classes.cleaning.cleaning_pipeline import CleaningPipeline
from classes.export.export_manager import ExportManager, ExportPayload
from classes.loaders.loader_factory import LoaderFactory
from classes.loaders.schema_mapper import SchemaMapper, SchemaMap
from classes.models.cleaning_action import CleaningAction
from classes.models.cleaning_config import CleaningConfig
from classes.models.cleaning_report import CleaningReport
from classes.models.dataset_context import DatasetContext
from classes.models.quality_report import QualityReport
from classes.models.student_schema import StudentSchema
from classes.models.validation_issue import ValidationResult
from classes.reporting.data_comparer import DataComparer
from classes.reporting.report_generator import ReportGenerator
from classes.validation.validation_engine import ValidationEngine
from utilities.config import CONFIG, AppConfig
from utilities.constants import EXPORT_EXCEL
from utilities.exceptions import EmptyDatasetError, MissingColumnError
from utilities.file_utils import validate_size
from utilities.logger import get_logger
from utilities.state import AppState

logger = get_logger(__name__)


class AppController:
    """Orchestrate the domain classes for one user session."""

    def __init__(self, state: AppState, config: AppConfig = CONFIG) -> None:
        self._state = state
        self._config = config
        self._mapper = SchemaMapper()
        self._analyzer = DataAnalyzer(config)
        self._engine = ValidationEngine(config=config)
        self._pipeline = CleaningPipeline.build_default()
        self._exporter = ExportManager()
        self._comparer = DataComparer()
        self._reports = ReportGenerator()

    # -- state -----------------------------------------------------------
    @property
    def state(self) -> AppState:
        """Return the session state wrapper."""
        return self._state

    @property
    def context(self) -> DatasetContext | None:
        """Return the active dataset context."""
        return self._state.context

    def require_context(self) -> DatasetContext:
        """Return the context or raise a friendly error."""
        context = self._state.context
        if context is None:
            raise EmptyDatasetError("Please upload a dataset first.")
        return context

    # -- loading ---------------------------------------------------------
    def load_dataset(
        self,
        file_name: str,
        data: bytes,
        *,
        sheet_name: str | None = None,
        encoding: str | None = None,
    ) -> DatasetContext:
        """Parse an uploaded file, map its columns and store the context."""
        validate_size(len(data), self._config.max_upload_mb)
        loader = LoaderFactory.create(file_name)
        original = loader.load(
            data, file_name=file_name, sheet_name=sheet_name, encoding=encoding
        )
        return self._store(original, file_name, len(data), sheet_name)

    def load_sample(self, path: str | Path) -> DatasetContext:
        """Load one of the bundled sample datasets."""
        sample = Path(path)
        if not sample.exists():
            raise EmptyDatasetError(f"Sample file not found: {sample.name}")
        return self.load_dataset(sample.name, sample.read_bytes())

    def apply_schema(
        self, overrides: dict[str, str | None] | None = None
    ) -> DatasetContext:
        """Re-map the original headers using manual overrides."""
        context = self.require_context()
        original = context.original_df
        return self._store(
            original,
            context.source_name,
            context.source_size,
            context.sheet_name,
            overrides=overrides,
        )

    def _store(
        self,
        original: pd.DataFrame,
        file_name: str,
        size: int,
        sheet_name: str | None,
        *,
        overrides: dict[str, str | None] | None = None,
    ) -> DatasetContext:
        """Map the schema, validate the contract and build the context."""
        mapped, schema_map = self._mapper.map(original, overrides)
        self._check_contract(schema_map)

        context = DatasetContext(
            original_df=original,
            raw_df=mapped,
            source_name=file_name,
            source_size=size,
            sheet_name=sheet_name,
            schema_map=schema_map.mapping,
            unmapped_columns=schema_map.unmapped,
        )
        self._state.context = context
        logger.info("Dataset ready: %s", context.source_label)
        return context

    @staticmethod
    def _check_contract(schema_map: SchemaMap) -> None:
        """Raise when not a single required column could be identified."""
        required = set(StudentSchema.required_names())
        if required and required.issubset(set(schema_map.missing_required)):
            found = ", ".join(sorted(schema_map.mapping.values())) or "none"
            raise MissingColumnError(
                "The file does not contain a student ID or a student name column. "
                f"Columns recognised: {found}. Rename the headers or map them "
                "manually on the upload page."
            )

    # -- analysis --------------------------------------------------------
    def analyze(self, force: bool = False) -> tuple[QualityReport, ValidationResult]:
        """Analyse and validate the working data (cached per data version)."""
        context = self.require_context()
        signature = (context.row_count, context.column_count, context.cleaned_at)
        if (
            not force
            and context.analyzed_signature == signature
            and context.current_report is not None
            and context.validation is not None
        ):
            return context.current_report, context.validation

        dataframe = context.working_df
        validation = self._engine.run(dataframe)
        report = self._analyzer.analyze(dataframe, validation)

        context.validation = validation
        context.analyzed_at = datetime.now(timezone.utc)
        context.analyzed_signature = signature
        if context.is_cleaned:
            context.quality_after = report
        else:
            context.quality_before = report
        return report, validation

    def validation(self) -> ValidationResult:
        """Return the validation result for the current data."""
        _, validation = self.analyze()
        return validation

    # -- cleaning --------------------------------------------------------
    def preview_cleaning(self, config: CleaningConfig) -> list[CleaningAction]:
        """Return what the cleaning run would change, without applying it."""
        context = self.require_context()
        return self._pipeline.dry_run(context.working_df, config)

    def clean(self, config: CleaningConfig) -> CleaningReport:
        """Run the cleaning pipeline and store the report."""
        context = self.require_context()
        started = datetime.now(timezone.utc)

        before = context.working_df
        validation_before = self._engine.run(before)
        report_before = self._analyzer.analyze(before, validation_before)

        cleaned, actions = self._pipeline.run(before, config)
        if cleaned.empty:
            raise EmptyDatasetError(
                "The cleaning options removed every row. Please relax the "
                "missing-value settings and try again."
            )

        context.set_working(cleaned)
        validation_after = self._engine.run(cleaned)
        report_after = self._analyzer.analyze(cleaned, validation_after)
        comparison = self._comparer.compare(report_before, report_after)

        finished = datetime.now(timezone.utc)
        report = CleaningReport(
            dataset_name=context.source_label,
            actions=actions,
            comparison=comparison,
            started_at=started,
            finished_at=finished,
            config_summary=config.describe(),
            notes=self._build_notes(actions, report_after),
        )

        context.quality_before = report_before
        context.quality_after = report_after
        context.validation = validation_after
        context.actions = actions
        context.mark_cleaned(report)
        context.analyzed_signature = (
            context.row_count,
            context.column_count,
            context.cleaned_at,
        )
        context.analyzed_at = finished

        self._state.message = (
            f"Cleaning finished — quality score {report.score_before:.1f} → "
            f"{report.score_after:.1f}."
        )
        return report

    @staticmethod
    def _build_notes(
        actions: list[CleaningAction], report_after: QualityReport
    ) -> list[str]:
        """Create human notes that explain the most important outcomes."""
        notes: list[str] = []
        for action in actions:
            if action.affected and action.details:
                notes.append(f"{action.label}: {action.details}")
        if report_after.invalid_cells:
            notes.append(
                f"{report_after.invalid_cells} values still need attention. "
                "Review them on the data quality page."
            )
        if report_after.missing_cells:
            notes.append(
                f"{report_after.missing_cells} cells are still empty. Identity "
                "fields are never filled automatically."
            )
        return notes

    # -- reset -----------------------------------------------------------
    def reset_working(self) -> DatasetContext:
        """Undo every cleaning step and keep the loaded dataset."""
        context = self.require_context()
        context.reset_working()
        self._state.message = "Cleaning undone — the dataset is back to its original state."
        return context

    def reset_all(self) -> None:
        """Forget the dataset and every option."""
        self._state.reset()

    # -- export ----------------------------------------------------------
    def export(self, export_format: str, include_report: bool = True) -> ExportPayload:
        """Build a download payload for the current working data."""
        context = self.require_context()
        dataframe = context.working_df
        if dataframe.empty:
            raise EmptyDatasetError("There is no data to export.")

        summary = None
        options = None
        issues = None
        if include_report and context.cleaning_report:
            report = context.cleaning_report
            if report.comparison:
                summary = report.comparison.summary_frame()
            options = report.config_frame()
        if include_report and context.validation:
            issues = context.validation.to_frame().head(5000)

        return self._exporter.export(
            dataframe,
            export_format,
            base_name=context.source_name,
            report=summary,
            issues=issues,
            options=options,
        )

    def export_formats(self) -> tuple[str, ...]:
        """Return the formats the export page offers."""
        formats = list(self._exporter.formats())
        # Excel first: it is the richer deliverable.
        if EXPORT_EXCEL in formats:
            formats.remove(EXPORT_EXCEL)
            formats.insert(0, EXPORT_EXCEL)
        return tuple(formats)

    def report_markdown(self) -> str:
        """Return the cleaning report as Markdown."""
        context = self.require_context()
        if not context.cleaning_report:
            raise EmptyDatasetError("Run the cleaning step to generate a report.")
        return self._reports.to_markdown(context.cleaning_report)

    def report_html(self) -> str:
        """Return the cleaning report as HTML."""
        context = self.require_context()
        if not context.cleaning_report:
            raise EmptyDatasetError("Run the cleaning step to generate a report.")
        return self._reports.to_html(context.cleaning_report)

    def report_json(self) -> str:
        """Return the cleaning report as JSON."""
        context = self.require_context()
        if not context.cleaning_report:
            raise EmptyDatasetError("Run the cleaning step to generate a report.")
        return self._reports.to_json(context.cleaning_report)
