# Sahulat — Student Data Cleaning Studio

Sahulat is a Streamlit application for school administrators, teachers and data
assistants who receive messy student exports. Upload a CSV or Excel workbook,
see exactly what is wrong with it, clean a **copy** of the data step by step,
review an audit report, and download a tidy CSV or formatted Excel workbook.

The original upload is never modified — not on disk and not in memory.

Streamlit Deploy Link: https://gul1983-sahulat-student-data-clean-app-gha7o9.streamlit.app/

```
Upload  →  Analyse  →  Clean  →  Report  →  Export
```

---

## Highlights

| Requirement | How Sahulat meets it |
|---|---|
| Upload CSV / XLSX | `classes/loaders/` with a loader factory, encoding fallback and worksheet picker |
| Data analysis | Quality score, row/column counts, missing values, duplicates, detected dtypes, invalid values |
| Remove duplicates | Exact duplicates **and** repeated student IDs (keeps the most complete row) |
| Handle missing values | Automatic, drop rows, median, mode, constant, or drop sparse columns |
| Standardise column names | Alias table maps real-world headers onto one canonical schema |
| Remove extra spaces | Trims padding, collapses double spaces, removes non-breaking spaces |
| Correct data types | Parses `"88%"`, `"1,240"`, mixed `DD/MM/YYYY` and `MM/DD/YYYY` dates |
| Validate e-mail / age / marks | Dedicated validation rules with cell-level messages |
| Handle inconsistent records | Gender/class/section vocabularies, name casing, phone normalisation |
| Never overwrite the original | Three immutable datasets in `DatasetContext`; cleaning works on a copy |
| OOP | Abstraction, inheritance, polymorphism and encapsulation throughout |
| Modern UI | Sidebar navigation, dashboard, metrics, ECharts charts, tables, status messages |
| Export | Cleaned CSV and multi-sheet Excel (data + report + issues + options) |
| Error handling | One `AppError` hierarchy converted to friendly UI messages |
| Tests | 129 pytest tests (unit, integration and a Streamlit `AppTest` smoke test) |

---

## Tech stack

- **Python 3.10+** (developed and tested on 3.12)
- **Streamlit** — presentation layer only
- **pandas** and **NumPy** — data handling and analysis
- **OpenPyXL** — Excel reading and formatted export
- **pytest** — test suite

---

## Quick start

### 1. Create a virtual environment

Windows PowerShell:

```powershell
cd "D:\AI-Saylani\Data clean App"
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

macOS / Linux:

```bash
cd "Data clean App"
python3 -m venv .venv
source .venv/bin/activate
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

For the test suite and linter:

```bash
pip install -r requirements-dev.txt
```

### 3. Run the app

```bash
streamlit run app.py
```

Streamlit opens `http://localhost:8501` in your browser. If it does not, open
that URL manually.

### 4. Try the bundled sample

On the **Upload data** page click **Load sample dataset**. The sample is
deliberately messy so every cleaning feature has something to do.

---

## Using the app

| Page | What it does |
|---|---|
| **Dashboard** | Quality score, score breakdown, missing-value chart, pipeline progress and the next recommended step |
| **Upload data** | Upload CSV/XLSX, choose a worksheet or encoding, preview the first rows, inspect and edit the column mapping, or load the sample |
| **Data preview** | Compare the untouched upload with the current working data, search by name/ID/e-mail, limit rows and download what you see |
| **Quality analysis** | Column profiles, validation issues by severity/column/rule, category distributions, and suggested near-duplicate groups |
| **Clean data** | Toggle each cleaning step, choose a missing-value strategy, preview the impact, then apply to a copy |
| **Cleaning report** | Before/after metrics, per-column changes, every action, the options used, and Markdown/HTML/JSON downloads |
| **Export dataset** | Readiness checklist plus cleaned CSV or formatted Excel with optional report sheets |

### Suggested walkthrough

1. **Upload data** → *Load sample dataset*.
2. **Quality analysis** → look at the score, missing map and validation issues.
3. **Clean data** → keep the defaults, click **Preview changes**, then
   **Apply cleaning**.
4. **Cleaning report** → inspect what changed and download the report.
5. **Export dataset** → download the Excel workbook and open it in Excel.

At any point, **Start over** in the sidebar removes the dataset and every
derived result.

---

## Project structure

```
Data clean App/
├── app.py                      # Streamlit entrypoint (page config, sidebar, routing)
├── requirements.txt            # runtime dependencies
├── requirements-dev.txt        # test/lint dependencies
├── pytest.ini                  # pytest configuration
├── README.md
├── .gitignore
├── .streamlit/
│   └── config.toml             # theme, upload limit, telemetry off
├── assets/
│   ├── logo.svg
│   └── styles/main.css         # only the dashboard hero styling
├── application/                # presentation layer (the only Streamlit consumer)
│   ├── dependencies.py         # builds/returns the per-session StudentDataApp
│   ├── navigation.py           # st.navigation page registry
│   ├── components/             # cards, charts, tables, feedback helpers
│   └── app_pages/              # the seven page scripts
├── classes/                    # framework-free domain layer
│   ├── app_controller.py       # all use cases (load, analyse, clean, export, report)
│   ├── student_data_app.py     # session facade
│   ├── models/                 # schema, context, quality/comparison/report value objects
│   ├── loaders/                # BaseLoader → CSV/Excel loaders, factory, schema mapper
│   ├── analysis/               # missing, duplicate, type and outlier detectors + analyzer
│   ├── validation/             # BaseRule → 9 rules, engine
│   ├── cleaning/               # BaseCleaner → 8 cleaners, strategies, pipeline
│   ├── reporting/              # comparer and Markdown/HTML/JSON report generator
│   └── export/                 # BaseExporter → CSV/Excel exporters, export manager
├── utilities/                  # infrastructure and helpers (no UI logic)
│   ├── config.py               # frozen AppConfig + score weights
│   ├── constants.py            # stages, severities, formats, units
│   ├── exceptions.py           # AppError hierarchy
│   ├── column_aliases.py       # real-world header aliases
│   ├── regex_patterns.py       # compiled patterns
│   ├── value_checks.py         # shared parsing/validation primitives
│   ├── file_utils.py           # extension/size/sheet/filename helpers
│   ├── formatting.py           # display formatting
│   ├── logger.py               # configured module logger
│   ├── state.py                # AppState over st.session_state (or a dict)
│   ├── styling.py              # CSS/logo/hero injection
│   └── sample_data_generator.py
├── sample_data/
│   ├── students_dirty.csv
│   ├── students_dirty.xlsx
│   └── README.md
└── tests/
    ├── conftest.py
    ├── test_value_checks.py
    ├── test_loaders.py
    ├── test_analysis.py
    ├── test_validation.py
    ├── test_cleaning.py
    ├── test_export.py
    ├── test_reporting.py
    ├── test_app_controller.py
    └── test_streamlit_app.py
```

### Layer rules

```
application/  →  classes/  →  utilities/
```

- `classes/` and `utilities/` never import Streamlit (except the two explicitly
  presentation helpers in `utilities/`), so the domain can be tested with plain
  dictionaries and DataFrames.
- Pages never build domain objects: they call one `AppController` obtained from
  `application.dependencies.get_app()`.
- `AppState` wraps `st.session_state`, which is really a mutable mapping, so the
  same controller works in tests with `{}`.

---

## OOP design

| Principle | Where it is used |
|---|---|
| **Abstraction** | `BaseLoader`, `BaseCleaner`, `BaseRule`, `BaseExporter`, `MissingStrategy` are abstract interfaces |
| **Inheritance** | `CSVLoader`/`ExcelLoader`, 8 cleaners, 9 rules, `CSVExporter`/`ExcelExporter`, 4 fill strategies |
| **Polymorphism** | The pipeline calls `cleaner.clean(...)`; the engine calls `rule.validate(...)`; the factory returns a `BaseLoader` regardless of format |
| **Encapsulation** | `DatasetContext` returns defensive copies; `AppState` hides session keys; configuration is a frozen dataclass |

The **template method** pattern appears in `BaseLoader.load`, `BaseCleaner.clean`,
`BaseRule.validate` and `BaseExporter.export`: the algorithm is fixed, the
format/step-specific part is implemented by the subclass. The **factory** pattern
picks loaders and exporters, the **strategy** pattern picks a missing-value fill,
and `CleaningPipeline` is a **composite** of cleaners.

---

## Data quality score

```
score = 100 × (0.40·completeness + 0.20·uniqueness + 0.25·validity + 0.15·consistency)
```

- **Completeness** — non-missing cells / total cells.
- **Uniqueness** — 1 − duplicate rows / total rows.
- **Validity** — 1 − validation issues / checked cells.
- **Consistency** — 1 − formatting anomalies / text cells (padding, double
  spaces, non-Title-Case names/cities, non-lower-case e-mails, non-canonical
  gender, non-upper-case section).

Grades: **Excellent** ≥ 95, **Good** ≥ 85, **Needs work** ≥ 70, otherwise
**Poor**.

Identity fields (`student_id`, `full_name`, `email`, `phone`) are never invented.
When they are missing the row is dropped (configurable for the first two) or the
cell is left empty for a human to fix.

---

## Export

- **CSV** — UTF-8 with a byte-order mark so Excel opens it correctly.
- **Excel** — formatted workbook with these sheets:
  1. `Cleaned data`
  2. `Cleaning report` (before/after summary)
  3. `Issues` (remaining validation problems)
  4. `Options` (the cleaning switches used)

Download names are derived from the source file, e.g.
`students_dirty_cleaned.xlsx`.

---

## Error handling

Every handled problem derives from `AppError`:

- `UnsupportedFormatError` — extension is not CSV/TXT/XLSX/XLSM.
- `DataLoadError` — the file cannot be parsed (bad encoding, corrupt workbook,
  missing worksheet).
- `EmptyDatasetError` — zero-byte file, no rows, no columns, or cleaning removed
  everything.
- `MissingColumnError` — neither a student ID nor a name column could be found.
- `ExportError` — serialisation failed.

Pages catch `AppError` and show `st.error(...)` with an actionable message; the
entrypoint has a final safety net around `page.run()`.

---

## Tests

```bash
# everything
pytest

# fast domain tests only (no Streamlit runtime)
pytest -m "not ui"

# Streamlit AppTest smoke test
pytest -m ui

# integration tests against the sample dataset
pytest -m integration

# with coverage (install requirements-dev.txt first)
pytest --cov=classes --cov=utilities --cov=application
```

The suite covers value parsing, loaders and schema mapping, the analyzer and its
detectors, every validation rule, every cleaner and the pipeline, exporters and
report rendering, the controller end-to-end, defensive copies, session state and
the real Streamlit flow (upload sample → analyse → clean → report → export).

---

## Regenerating the sample data

The generator is deterministic:

```bash
python -m utilities.sample_data_generator
```

It rewrites `sample_data/students_dirty.csv` and `students_dirty.xlsx` with 320
base students plus intentional duplicates, malformed values, mixed dates and
inconsistent categories. See `sample_data/README.md` for the details.

---

## Troubleshooting

| Problem | Fix |
|---|---|
| `streamlit: command not found` | Activate the virtual environment, then `pip install -r requirements.txt` |
| Excel file will not open | Re-save it as `.xlsx` (legacy `.xls` is not supported by OpenPyXL) |
| CSV shows one column | Pick another **Text encoding**, or re-export the file as comma-separated |
| “No loader is registered for …” | Only `.csv`, `.txt`, `.xlsx` and `.xlsm` are supported |
| Page shows “No dataset loaded yet” | Start on **Upload data** or use the sample dataset |
| Cleaning removed every row | Relax the missing-value strategy or turn off “drop rows” |
| Port 8501 already in use | `streamlit run app.py --server.port 8502` |

---

## License

Released for educational and internal school use. Adapt freely.
