<div align="center">

# 📈 Prepare Time Series

### Leakage-free data engineering pipeline for daily SKU demand

*Swynex Technologies · ML Engineer Internship · Curriculum V2 · Task 01*

![Python](https://img.shields.io/badge/Python-3.12+-3776AB?style=for-the-badge&logo=python&logoColor=white)
![pandas](https://img.shields.io/badge/pandas-Data%20Engineering-150458?style=for-the-badge&logo=pandas&logoColor=white)
![pytest](https://img.shields.io/badge/pytest-13%2F13%20passing-0A9EDC?style=for-the-badge&logo=pytest&logoColor=white)
![Validation](https://img.shields.io/badge/Validation-T01--T04%20%7C%20G01--G05-2ea44f?style=for-the-badge)
![Leakage](https://img.shields.io/badge/Data%20Leakage-None-success?style=for-the-badge)

[Quick Start](#-quick-start) · [Pipeline](#-pipeline) · [Results](#-validation-results) · [Outputs](#-outputs) · [Author](#-author)

</div>

---

## 🎯 Overview

This project loads daily SKU demand records, validates them strictly, sorts them chronologically per SKU, and audits every SKU for missing calendar dates, **without ever imputing, interpolating, or altering a single demand value**.

<table>
<tr>
<td width="33%" align="center">

### 🛡️ Safe
Every valid row preserved. 1:1 record parity asserted on each run.

</td>
<td width="33%" align="center">

### 🔒 Leakage-Free
No future values used. No backfill. No fabricated `units` or `promotion`.

</td>
<td width="33%" align="center">

### ♻️ Reproducible
Stable mergesort, SHA-256 input hash, root-relative paths.

</td>
</tr>
</table>

---

## 🔄 Pipeline

```mermaid
flowchart TD
    A[📥 practice-data.csv<br/>160 records] --> B[1 · Data Loader<br/>safe ingestion, sku as string]
    B --> C[2 · Data Validator<br/>schema · nulls · ISO dates · domains · unique keys]
    C --> D[3 · Time Series Processor<br/>stable sort + parity check]
    D --> E[📄 clean_series.csv]
    D --> F[4 · Gap Detector<br/>independent per-SKU audit]
    F --> G[📄 gap_report.csv]
    F --> H[📄 data_quality_report.txt]
```

| Stage | Module | Responsibility |
| :---: | :--- | :--- |
| 1 | `data_loader.py` | Checks file existence and size, preserves `sku` as string |
| 2 | `data_validator.py` | Fail-fast validation of columns, nulls, dates, value domains, unique `(sku, date)` |
| 3 | `time_series_processor.py` | Stable mergesort by `sku` ↑ then `date` ↑ with input/output parity check |
| 4 | `gap_detector.py` | Detects missing dates within each SKU's own observed range |

---

## 📊 Dataset Snapshot

| Metric | Value |
| :--- | :--- |
| 📦 Records / fields | **160** rows · 4 fields (`date`, `sku`, `units`, `promotion`) |
| 📅 Date range | `2026-01-01` → `2026-02-23` |
| 🏷️ SKU-01 | 54 records · 0 missing dates |
| 🏷️ SKU-02 | 53 records · 0 missing dates |
| 🏷️ SKU-03 | 53 records · 0 missing dates |
| ✅ Nulls / duplicates | 0 / 0 |
| 🔢 `units` · `promotion` | integer `15–41` · binary `{0, 1}` |

<sub>Input SHA-256: `fb5b2c6c2d19513a49b207f7611e6cfbc0f859ab47ce639ff6cfd12553f608a9`</sub>

---

## 🧠 Design Decisions

- **Per-SKU calendars:** gaps are checked only inside each SKU's own `[min_date, max_date]`, so SKU-02 and SKU-03 ending on `2026-02-22` never trigger false gaps on `2026-02-23`.
- **Strict contracts:** ISO `YYYY-MM-DD` dates, unique `(sku, date)` keys, non-negative integer `units`, binary `promotion`.
- **Report, don't repair:** missing dates are reported, never filled.

📘 Full details in [`assumptions.md`](assumptions.md).

---

## 🚀 Quick Start

Requires **Python 3.12+**. All paths resolve from the repository root, so scripts run from any directory.

```powershell
git clone https://github.com/leopears2008-cell/SWYNEX-ML-Internship-Task.git
cd SWYNEX-ML-Internship-Task

python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

| Goal | Command |
| :--- | :--- |
| ▶️ Run the pipeline | `python src/main.py` |
| 🧪 Run validation cases | `python src/run_validation.py` |
| ✅ Run test suite | `pytest -v` |

---

## 📤 Outputs

| File | Description |
| :--- | :--- |
| `output/clean_series.csv` | 160 sorted records, original values unchanged |
| `output/gap_report.csv` | Per-SKU continuity audit with `NO_GAPS_DETECTED` status for all 3 SKUs |
| `output/data_quality_report.txt` | Timestamped run summary, input hash, schema checks, leakage guarantees |

<details>
<summary><b>🔍 Sample output (click to expand)</b></summary>

**clean_series.csv**
```csv
date,sku,units,promotion
2026-01-01,SKU-01,<units>,<promo>
2026-01-02,SKU-01,<units>,<promo>
```

**gap_report.csv columns**
```csv
sku,missing_date,previous_observed_date,next_observed_date,
observed_start_date,observed_end_date,missing_days_in_gap,status
