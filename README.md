# SWYNEX-ML-Internship-Task-01: Prepare Time Series

A reproducible, leakage-free Python and pandas data engineering pipeline for **Swynex Technologies ML Engineer Internship – Curriculum V2, Task 01: Prepare Time Series**.

## 1. Objective
- Load and validate daily SKU demand records from `data/raw/practice-data.csv` without silently discarding or altering valid observations.
- Sort observations chronologically per SKU (`sku` ascending, `date` ascending) into `output/clean_series.csv`.
- Detect missing calendar dates independently per SKU into `output/gap_report.csv` **without using future values or artificial demand imputation**.

---

## 2. Project Workflow
```text
data/raw/practice-data.csv (160 records, unmodified)
   │
   ▼
[1. src/data_loader.py] ──► Checks file existence & size; preserves `sku` as string
   │
   ▼
[2. src/data_validator.py] ──► Validates columns, nulls, ISO dates, domain values, unique (sku, date)
   │
   ▼
[3. src/time_series_processor.py] ──► Stable mergesort (sku asc, date asc) + 1:1 parity check
   │
   ├──────────────────────────────────────────┐
   ▼                                          ▼
output/clean_series.csv         [4. src/gap_detector.py]
(160 rows, exact original values)  Independent per-SKU daily calendar audit
                                              │
                                              ▼
                                output/gap_report.csv & output/data_quality_report.txt
```

---

## 3. Repository Structure
```text
SWYNEX-ML-Internship-Task-01/
├── data/
│   ├── raw/
│   │   └── practice-data.csv        # Unmodified official input (160 rows, 4 fields)
│   └── reference/
│       ├── data-dictionary.csv      # Official schema & field units
│       └── validation-template.csv  # Official validation case template
├── src/
│   ├── __init__.py
│   ├── main.py                      # Pipeline CLI entrypoint
│   ├── data_loader.py               # Safe CSV ingestion
│   ├── data_validator.py            # Fail-fast schema, type & constraint validation
│   ├── time_series_processor.py     # SKU/date sorting & record-preservation check
│   ├── gap_detector.py              # Leakage-free per-SKU daily gap detection
│   └── run_validation.py            # Executes T01-T04 and G01-G05 with evidence logs
├── output/
│   ├── clean_series.csv             # Sorted clean time series (160 records)
│   ├── gap_report.csv               # Per-SKU calendar continuity report
│   └── data_quality_report.txt      # Timestamped execution & SHA-256 quality audit
├── tests/
│   └── test_pipeline.py             # 13 automated pytest unit & leakage tests
├── validation/
│   ├── validation_results.csv       # Completed validation table (T01-T04)
│   ├── gap_detection_tests.csv      # Gap-detection suite results (G01-G05)
│   ├── synthetic_data/              # Isolated synthetic test CSVs (T02-T04)
│   └── evidence/                    # Genuine captured execution & pytest logs
├── docs/
│   ├── README.md                    # Official rubric & document index
│   ├── task-brief.pdf               # Official task brief (reference PDF)
│   ├── learning-guide.pdf           # Official learning guide (reference PDF)
│   └── submission-checklist.pdf     # Official submission checklist (reference PDF)
├── assumptions.md                   # Detailed assumptions, leakage rules & limitations
├── requirements.txt                 # Minimal dependencies (pandas, pytest)
├── .gitignore
└── README.md
```

---

## 4. Dataset Summary & Actual Inspection Findings
Verified directly against `data/raw/practice-data.csv` (SHA-256: `fb5b2c6c2d19513a49b207f7611e6cfbc0f859ab47ce639ff6cfd12553f608a9`):

| Metric | Verified Value |
| :--- | :--- |
| Total records / columns | `160` rows / `4` fields (`date`, `sku`, `units`, `promotion`) |
| Overall date range | `2026-01-01` to `2026-02-23` |
| `SKU-01` observed window | `54` records (`2026-01-01` to `2026-02-23`, `0` missing dates) |
| `SKU-02` observed window | `53` records (`2026-01-01` to `2026-02-22`, `0` missing dates) |
| `SKU-03` observed window | `53` records (`2026-01-01` to `2026-02-22`, `0` missing dates) |
| Missing values / Duplicates | `0` nulls / `0` duplicate `(sku, date)` keys |
| `units` / `promotion` domain | `units`: integer `15`–`41`; `promotion`: binary `[0, 1]` |

---

## 5. Installation & Execution (From Repository Root)
Requires **Python 3.12+**. All paths resolve relative to the repository root (`PROJECT_ROOT`), so scripts work regardless of working directory.

### Windows PowerShell
```powershell
git clone https://github.com/leopears2008-cell/SWYNEX-ML-Internship-Task.git
cd SWYNEX-ML-Internship-Task

python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

# Run main pipeline
python src/main.py

# Run validation cases (T01-T04 & G01-G05)
python src/run_validation.py

# Run automated test suite
pytest -v
```

---

## 6. Methodology, Data Leakage Prevention & Assumptions
- **Sorting**: Stable `mergesort` by `sku` ascending, then parsed `date` ascending (`src/time_series_processor.py`). Input-to-output parity is asserted on every run.
- **Gap detection**: Inspects only consecutive calendar dates within each SKU's own observed `[min_date, max_date]` range (`src/gap_detector.py`). Never reads, interpolates, backfills, or fabricates `units` or `promotion`.
- **Assumptions & limitations**: Enforces strict ISO `YYYY-MM-DD` dates, unique `(sku, date)` keys, non-negative integer `units`, binary `{0, 1}` `promotion`, and daily granularity within each SKU's observed span (so `SKU-02`/`SKU-03` ending on `2026-02-22` do not trigger false gaps on `2026-02-23`). See [assumptions.md](assumptions.md) for complete documentation.

---

## 7. Validation & Test Results
| Check ID | Scope | Status | Evidence |
| :--- | :--- | :--- | :--- |
| `T01` | Normal input (`data/raw/practice-data.csv`) | `PASS` | `validation/evidence/t01_normal_input.log` |
| `T02` | Empty CSV (0 rows) and missing file path | `PASS` | `validation/evidence/t02_empty_and_missing_input.log` |
| `T03` | Duplicate `(SKU-01, 2026-01-02)` key rejection | `PASS` | `validation/evidence/t03_duplicate_key_violation.log` |
| `T04` | Synthetic missing date (`2026-01-03` omitted, no imputation) | `PASS` | `validation/evidence/t04_synthetic_missing_date.log` |
| `G01`–`G05` | Multi-SKU, multi-day, single-row & empty gap checks | `PASS` (`5/5`) | `validation/evidence/gap_detection_suite.log` |
| `pytest` | Full automated unit, validation & leakage suite | `PASS` (`13/13`) | `validation/evidence/pytest_results.log` |

---

## 8. Output File Descriptions
- `output/clean_series.csv`: Sorted time series (`date,sku,units,promotion`), `160` records preserved unchanged.
- `output/gap_report.csv`: Per-SKU gap audit (`sku,missing_date,previous_observed_date,next_observed_date,observed_start_date,observed_end_date,missing_days_in_gap,status`), explicitly reporting `NO_GAPS_DETECTED` (`missing_days_in_gap=0`) across all 3 SKUs.
- `output/data_quality_report.txt`: Timestamped execution summary with relative paths, input SHA-256, schema checks, per-SKU continuity ranges, and leakage guarantees.
- `validation/validation_results.csv` & `validation/gap_detection_tests.csv`: Machine-readable validation tables backed by raw logs in `validation/evidence/`.
