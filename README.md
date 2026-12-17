# Swynex ML Internship: Task 01, Prepare Time Series

A reproducible, leakage-free pandas pipeline that cleans daily SKU demand data and audits it for missing calendar dates, without ever imputing or altering demand values.

**Stack:** Python 3.12 · pandas · pytest

---

## What It Does

| Step | Module | Result |
| :--- | :--- | :--- |
| Load | `data_loader.py` | Safe CSV ingestion, `sku` kept as string |
| Validate | `data_validator.py` | Fail-fast checks on schema, nulls, ISO dates, domains, unique `(sku, date)` |
| Sort | `time_series_processor.py` | Stable mergesort by `sku`, then `date`, with 1:1 record parity check |
| Audit | `gap_detector.py` | Independent per-SKU missing-date detection |

**Outputs**
- `output/clean_series.csv`: 160 sorted records, original values unchanged
- `output/gap_report.csv`: per-SKU calendar continuity report
- `output/data_quality_report.txt`: timestamped run summary with input SHA-256

---

## Key Design Decisions

- **No data leakage:** gap detection only looks at each SKU's own observed `[min_date, max_date]` range. It never reads, interpolates, backfills, or fabricates `units` or `promotion`.
- **No silent changes:** every valid row is preserved, and parity is asserted on each run.
- **Strict validation:** ISO `YYYY-MM-DD` dates, unique `(sku, date)` keys, non-negative integer `units`, binary `promotion`.
- **No false gaps:** SKUs ending on `2026-02-22` are not flagged for `2026-02-23`.

Full details are in [assumptions.md](assumptions.md).

---

## Dataset Snapshot

| Metric | Value |
| :--- | :--- |
| Records / fields | 160 / 4 (`date`, `sku`, `units`, `promotion`) |
| Date range | 2026-01-01 to 2026-02-23 |
| SKU-01 | 54 records, 0 missing dates |
| SKU-02 | 53 records, 0 missing dates |
| SKU-03 | 53 records, 0 missing dates |
| Nulls / duplicates | 0 / 0 |
| Input SHA-256 | `fb5b2c6c2d19513a49b207f7611e6cfbc0f859ab47ce639ff6cfd12553f608a9` |

---

## Sample Output

**`output/clean_series.csv`** (sorted by `sku`, `date`)
```csv
date,sku,units,promotion
2026-01-01,SKU-01,...,...
2026-01-02,SKU-01,...,...
```

**`output/gap_report.csv`** (columns)
```csv
sku,missing_date,previous_observed_date,next_observed_date,observed_start_date,observed_end_date,missing_days_in_gap,status
```
All three SKUs report `NO_GAPS_DETECTED` with `missing_days_in_gap=0`.

---

## Quick Start

```powershell
git clone https://github.com/leopears2008-cell/SWYNEX-ML-Internship-Task.git
cd SWYNEX-ML-Internship-Task

python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

python src/main.py            # run the pipeline
python src/run_validation.py  # run T01-T04 and G01-G05
pytest -v                     # run the test suite
```

All paths resolve from the repository root, so scripts work from any directory.

---

## Validation Results

| Check | Scope | Status |
| :--- | :--- | :--- |
| T01 | Normal input | PASS |
| T02 | Empty CSV and missing file | PASS |
| T03 | Duplicate `(SKU-01, 2026-01-02)` rejected | PASS |
| T04 | Synthetic missing date, no imputation | PASS |
| G01-G05 | Multi-SKU, multi-day, single-row, empty gap checks | PASS (5/5) |
| pytest | Unit, validation and leakage tests | PASS (13/13) |

Raw logs are in `validation/evidence/`.

---

## Repository Structure

```text
├── data/            raw input and reference schema
├── src/             pipeline modules and CLI entrypoint
├── output/          clean series, gap report, quality report
├── tests/           13 pytest unit and leakage tests
├── validation/      result tables, synthetic data, evidence logs
├── docs/            official task PDFs, rubric and specification notes
└── assumptions.md
```

---

## Author

**Leo Pears**
2nd-year B.E. Information Technology, Sathyabama Institute of Science and Technology
Aspiring AI/ML Engineer · AI Intern at InAmigos Foundation

- GitHub: [leopears2008-cell](https://github.com/leopears2008-cell)
- LinkedIn: `<your LinkedIn URL>`
- Email: `<your email>`
