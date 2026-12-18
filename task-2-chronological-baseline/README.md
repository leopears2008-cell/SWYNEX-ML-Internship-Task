
<div align="center">

# 📈 Swynex Chronological Baseline

### Leakage-Free Demand Forecasting · Last-Value vs. Moving-Average

**Swynex Technologies · ML Engineer Internship · Task 02**

![Python](https://img.shields.io/badge/Python-3.12+-3776AB?logo=python&logoColor=white)
![pandas](https://img.shields.io/badge/pandas-150458?logo=pandas&logoColor=white)
![NumPy](https://img.shields.io/badge/NumPy-013243?logo=numpy&logoColor=white)
![Matplotlib](https://img.shields.io/badge/Matplotlib-11557c)
![pytest](https://img.shields.io/badge/tested%20with-pytest-0A9EDC?logo=pytest&logoColor=white)
![CI](https://img.shields.io/badge/CI-GitHub%20Actions-2088FF?logo=githubactions&logoColor=white)
![Leakage](https://img.shields.io/badge/data%20leakage-none-success)
![License](https://img.shields.io/badge/license-see%20LICENSE-blue)

> ⚠️ *Simulated demand forecasting practice project completed as part of an internship assignment. It does not represent a real client deployment.*

</div>

---

## 📑 Table of Contents

- [🎯 Overview](#-overview)
- [🏆 Results at a Glance](#-results-at-a-glance)
- [🗂️ Dataset](#️-dataset)
- [🔄 Pipeline Flowchart](#-pipeline-flowchart)
- [🧠 Methodology](#-methodology)
- [📊 Detailed Results](#-detailed-results)
- [🖼️ Visualizations](#️-visualizations)
- [🏗️ Project Structure](#️-project-structure)
- [🚀 Getting Started](#-getting-started)
- [📚 Documentation](#-documentation)

---

## 🎯 Overview

This project implements, validates, and compares **two leakage-free chronological demand forecasting baselines** on daily SKU-level simulated demand data.

| # | Baseline | Formula |
| :-: | :--- | :--- |
| 1 | **Last-Value (Naive Persistence)** | $\text{Forecast}(t) = \text{Actual}(t-1)$ |
| 2 | **Moving Average** (window $k$, default $k=3$) | $\text{Forecast}(t) = \text{Mean}(\text{previous } k \text{ observations})$ |

Building on **Task 01's** strict data-engineering foundation:

- ✅ Text-preserved SKU identifiers
- ✅ Strict ISO date validation
- ✅ Duplicate-key rejection
- ✅ Zero silent imputation
- ✅ Per-SKU continuity auditing

Task 02 evaluates both baselines on a strict **80:20 per-SKU chronological holdout**, so no future observation ever leaks into training or forecast generation.

---

## 🏆 Results at a Glance

| Metric | Last-Value | Moving Average (k=3) | Improvement |
| :--- | :---: | :---: | :---: |
| **MAE** | 4.6970 | **3.7374** | ⬇️ 0.9596 units |
| **RMSE** | 5.6702 | **4.7666** | ⬇️ 0.9036 units |
| **MAPE (%)** | 14.1440 | **11.2612** | ⬇️ 2.8828 pp |
| **sMAPE (%)** | 14.2944 | **11.3376** | ⬇️ 2.9568 pp |

🥇 **Winner: Moving Average (k=3)** wins on every metric across **33 paired holdout observations**.

---

## 🗂️ Dataset

| | |
| :--- | :--- |
| **Input file** | [`data/raw/practice-data.csv`](data/raw/practice-data.csv) |
| **Records / Fields** | 160 records · 4 fields |
| **SHA-256** | `fb5b2c6c2d19513a49b207f7611e6cfbc0f859ab47ce639ff6cfd12553f608a9` |
| **Data dictionary** | [`data/raw/data-dictionary.csv`](data/raw/data-dictionary.csv) |
| **Validation template** | [`data/raw/validation-template.csv`](data/raw/validation-template.csv) |

### Schema

| Field | Example | Description |
| :--- | :--- | :--- |
| `date` | `2026-01-01` | ISO `YYYY-MM-DD` calendar date |
| `sku` | `SKU-01` | Synthetic product identifier, preserved strictly as text |
| `units` | `21` | Fictional daily demand (whole non-negative integer) |
| `promotion` | `0` | Fictional binary promotion flag (`0` or `1`) |

### Observed Summary

| SKU | Records | Date Range |
| :--- | :---: | :--- |
| `SKU-01` | 54 | 2026-01-01 → 2026-02-23 |
| `SKU-02` | 53 | 2026-01-01 → 2026-02-22 |
| `SKU-03` | 53 | 2026-01-01 → 2026-02-22 |

**Data quality:** 0 missing values · 0 duplicate `(sku, date)` keys · 0 calendar gaps
**Demand range:** 15 – 41 units (mean `28.38`, median `28.0`)

---

## 🔄 Pipeline Flowchart

```mermaid
flowchart TD
    A[("📄 practice-data.csv<br/>160 records")] --> B["🔐 Load Data<br/>SKU as text + SHA-256 provenance"]
    B --> C{"✅ Validation<br/>schema, ISO dates, duplicates,<br/>nulls, promotion in 0/1, units >= 0"}
    C -- "Fail" --> X["🛑 Raise error<br/>no silent drop or impute"]
    C -- "Pass" --> D["🔃 Stable Sort<br/>sku asc, date asc"]
    D --> E["🔎 Parity Check + Gap Audit"]
    E --> F[("💾 cleaned_data.csv")]
    F --> G["✂️ Chronological Split<br/>80:20 per SKU"]
    G --> H["🏋️ Train 80%<br/>earlier dates"]
    G --> I["🧪 Test 20%<br/>later dates"]
    H --> J["📉 Last-Value Baseline<br/>shift 1"]
    H --> K["📊 Moving-Average Baseline<br/>rolling k=3, shift 1"]
    I --> J
    I --> K
    J --> L["📏 Paired Evaluation<br/>MAE, RMSE, MAPE, sMAPE"]
    K --> L
    L --> M[("📁 outputs/<br/>forecasts, metrics, figures")]
    L --> N["🧾 Validation Suite T01-T12"]

    style A fill:#fff3e0,stroke:#fb8c00
    style F fill:#fff3e0,stroke:#fb8c00
    style M fill:#fff3e0,stroke:#fb8c00
    style X fill:#ffebee,stroke:#e53935
    style L fill:#e8f5e9,stroke:#43a047
    style C fill:#e3f2fd,stroke:#1e88e5
```

---

## 🧠 Methodology

### 1️⃣ Data Processing & Chronological Holdout

1. **Strict ingestion & validation:** `sku` loaded as text, ISO `YYYY-MM-DD` dates enforced, unique `(sku, date)` keys, non-negative integer `units`, binary `promotion`. Invalid or missing records are **never silently dropped or imputed**.
2. **Chronological sorting:** stable mergesort by `sku` then `date`, verified by 1:1 record-preservation parity checks and exported to `data/processed/cleaned_data.csv`.
3. **Why not random splitting?** Demand has temporal autocorrelation, trend, and promotional carryover. Shuffling leaks future demand levels into training and inflates accuracy. Chronological splitting guarantees `max(train_date) < min(test_date)` for every SKU.

```mermaid
gantt
    title Per-SKU 80:20 Chronological Holdout
    dateFormat YYYY-MM-DD
    axisFormat %b %d
    section SKU-01
    Train (43 days) :done, a1, 2026-01-01, 43d
    Test (11 days)  :active, a2, 2026-02-13, 11d
    section SKU-02
    Train (42 days) :done, b1, 2026-01-01, 42d
    Test (11 days)  :active, b2, 2026-02-12, 11d
    section SKU-03
    Train (42 days) :done, c1, 2026-01-01, 42d
    Test (11 days)  :active, c2, 2026-02-12, 11d
```

| SKU | Train | Test |
| :--- | :--- | :--- |
| `SKU-01` | 43 rows (`2026-01-01`–`2026-02-12`) | 11 rows (`2026-02-13`–`2026-02-23`) |
| `SKU-02` | 42 rows (`2026-01-01`–`2026-02-11`) | 11 rows (`2026-02-12`–`2026-02-22`) |
| `SKU-03` | 42 rows (`2026-01-01`–`2026-02-11`) | 11 rows (`2026-02-12`–`2026-02-22`) |

### 2️⃣ Baseline Models: One-Step-Ahead Forecasting

```mermaid
flowchart LR
    subgraph H["Known history (strictly before t)"]
        direction LR
        D1["t-3"] --> D2["t-2"] --> D3["t-1"]
    end
    D3 -- "Last-Value<br/>uses t-1 only" --> F1["Forecast t"]
    D1 -- "Moving Average<br/>mean of t-3, t-2, t-1" --> F2["Forecast t"]
    D2 --> F2
    D3 --> F2
    T["t (today)<br/>NEVER used as input"] -.-x F1
    T -.-x F2

    style T fill:#ffebee,stroke:#e53935,stroke-dasharray: 5 5
    style F1 fill:#e3f2fd,stroke:#1e88e5
    style F2 fill:#e8f5e9,stroke:#43a047
```

| Model | Implementation (per SKU, independently) |
| :--- | :--- |
| **Last-Value** | `units.shift(1)` |
| **Moving Average (k=3)** | `units.rolling(window=k, min_periods=k).mean().shift(1)` |

- **Horizon:** one-step-ahead (`h=1`) rolling-origin forecasts; at test date `t`, only observations `<= t-1` are used.
- **Insufficient history:** emits `NaN` (or raises `InsufficientHistoryError` when `strict_history=True`). Partial-window estimates are never fabricated.

### 3️⃣ Evaluation Metrics

| Metric | Meaning |
| :--- | :--- |
| **MAE** | Average absolute error, in units |
| **RMSE** | Root mean squared error; penalizes large misses such as promotion spikes |
| **MAPE** | Mean absolute percentage error; returns `NaN` safely if any actual is `0` |
| **sMAPE** | Symmetric percentage error; well-defined even at zero demand |

**Paired comparison:** any row with a `NaN` forecast is excluded from **both** models, so `evaluated_samples` is identical.

### 4️⃣ Validation Suite (T01–T12)

<details>
<summary><b>Click to expand the 12 validation checks</b></summary>

| ID | Check |
| :-: | :--- |
| T01 | Normal end-to-end execution |
| T02 | Empty / missing input files |
| T03 | Invalid dates |
| T04 | Duplicate `(sku, date)` keys |
| T05 | Null values |
| T06 | Invalid promotion values |
| T07 | Non-numeric units |
| T08 | Unsorted inputs |
| T09 | Insufficient moving-average history |
| T10 | Chronological leakage immunity and SKU isolation |
| T11 | Zero-demand MAPE safety |
| T12 | Byte-identical reproducibility |

</details>

---

## 📊 Detailed Results

Evaluated on **33 paired chronological holdout observations** (11 per SKU):

| Model | MAE | RMSE | MAPE (%) | sMAPE (%) | Samples |
| :--- | :---: | :---: | :---: | :---: | :---: |
| Last-Value Baseline | 4.6970 | 5.6702 | 14.1440 | 14.2944 | 33 |
| **Moving-Average Baseline (k=3)** | **3.7374** | **4.7666** | **11.2612** | **11.3376** | 33 |

> 💡 **Key finding:** Smoothing over the previous 3 days reduces sensitivity to single-day promotional spikes (`promotion=1` averages **31.09** units vs. **26.05** for non-promo days). Last-Value overshoots on the day after a spike, which Moving Average dampens.

---

## 🖼️ Visualizations

| Demand Over Time | SKU-Wise Demand Trends |
| :---: | :---: |
| ![Demand Over Time](outputs/figures/demand_over_time.png) | ![SKU Demand Trends](outputs/figures/sku_demand_trends.png) |

| Actual vs. Predicted (Holdout) | Model Performance Comparison |
| :---: | :---: |
| ![Actual vs Predicted](outputs/figures/actual_vs_predicted.png) | ![Model Comparison](outputs/figures/model_comparison.png) |

---

## 🏗️ Project Structure

<details>
<summary><b>Click to expand the full tree</b></summary>

```text
swynex-chronological-baseline/
├── .github/workflows/ci.yml              # GitHub Actions workflow running pytest
├── data/
│   ├── raw/
│   │   ├── practice-data.csv             # Official input (immutable)
│   │   ├── data-dictionary.csv           # Official field definitions
│   │   └── validation-template.csv       # Validation matrix template
│   ├── processed/
│   │   └── cleaned_data.csv              # Validated, sorted (sku, date) output
│   └── README.md
├── notebooks/
│   └── 01_chronological_baseline.ipynb   # Executed end-to-end baseline notebook
├── src/
│   ├── __init__.py
│   ├── data_loader.py                    # Safe CSV loading & SHA-256 provenance
│   ├── validation.py                     # Schema/domain validation & T01-T12 runner
│   ├── preprocessing.py                  # Stable sorting, parity check, EDA, gap audit
│   ├── baseline_models.py                # Chronological split + Last-Value & Moving-Average
│   ├── evaluation.py                     # Paired MAE, RMSE, MAPE, sMAPE evaluation
│   ├── visualization.py                  # Matplotlib EDA & forecast evaluation charts
│   └── main.py                           # End-to-end CLI orchestrator
├── tests/
│   ├── test_data_validation.py           # Loading, schema, null, duplicate & domain tests
│   ├── test_chronological_split.py       # Strict train < test precedence & history tests
│   ├── test_baseline_models.py           # Exactness, window config, isolation & no-leakage
│   └── test_evaluation.py                # Paired alignment, zero-demand MAPE, reproducibility
├── outputs/
│   ├── forecasts/forecasts.csv           # Holdout predictions (33 rows)
│   ├── metrics/model_comparison.csv      # Overall paired model comparison
│   ├── metrics/per_sku_comparison.csv    # Per-SKU metric breakdown
│   ├── metrics/split_summary.csv         # Per-SKU train/test date boundaries
│   ├── figures/                          # demand_over_time, sku_demand_trends, actual_vs_predicted, model_comparison
│   └── validation/                       # validation_results.csv, validation_report.md, logs & fixtures
├── reports/task2_report.md               # Comprehensive technical summary report
├── docs/
│   ├── assumptions.md                    # Data contracts & modeling assumptions
│   ├── methodology.md                    # Workflow, splitting, baselines & metrics guide
│   └── limitations.md                    # Known scope & modeling limitations
├── requirements.txt
├── LICENSE
└── README.md
```

</details>

**Tech stack:** Python 3.12+ · `pandas` · `numpy` · `matplotlib` · `pytest` · `jupyter` / `nbconvert`

---

## 🚀 Getting Started

### 1. Install (Windows PowerShell)

```powershell
git clone https://github.com/leopears2008-cell/swynex-chronological-baseline.git
cd swynex-chronological-baseline

python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### 2. Run the full pipeline and validation suite

```powershell
python -B src/main.py --with-validation
```

| Flag | Default | Purpose |
| :--- | :---: | :--- |
| `--train-ratio` | `0.8` | Chronological train fraction |
| `--ma-window` | `3` | Moving-average window `k` |
| `--input` | `data/raw/practice-data.csv` | Input CSV path |
| `--output-dir` | `outputs` | Output directory |

### 3. Run automated tests

```powershell
pytest -v
```

### 4. Execute the notebook end-to-end

```powershell
jupyter nbconvert --to notebook --execute --inplace notebooks/01_chronological_baseline.ipynb
```

---

## 📚 Documentation

| Document | Description |
| :--- | :--- |
| [`docs/assumptions.md`](docs/assumptions.md) | Input contracts, splitting rules, simulation scope |
| [`docs/methodology.md`](docs/methodology.md) | Pipeline workflow, splitting rationale, metric formulas |
| [`docs/limitations.md`](docs/limitations.md) | Univariate scope, small sample size, trend lag, schema constraints |
| [`reports/task2_report.md`](reports/task2_report.md) | Full Task 02 technical report |
| [`outputs/validation/validation_report.md`](outputs/validation/validation_report.md) | Detailed T01–T12 validation matrix and evidence links |

---

<div align="center">

**Built with 🧪 rigor and zero data leakage**

</div>
