# Assumptions, Decisions, and Limitations

This document records every data-handling assumption, design decision, and limitation for **Swynex Technologies ML Engineer Internship – Curriculum V2, Task 01: Prepare Time Series**.

To maintain strict transparency, **official task requirements** (from `task-brief.pdf`, `learning-guide.pdf`, `submission-checklist.pdf`, and `data-dictionary.csv`) are clearly separated from **additional engineering validation assumptions** implemented in code.

---

## 1. Official Task Requirements vs. Additional Validation Assumptions

### Official Requirements
1. **Input schema**: Use the four supplied fields (`date`, `sku`, `units`, `promotion`) and preserve `sku` as text and original field names/units.
2. **Primary objective**: Sort dates by SKU (`sku` ascending, `date` ascending) and detect daily calendar gaps without using future values.
3. **No silent modification**: Do not silently replace missing values; preserve all valid original records in `output/clean_series.csv`.
4. **No future-data leakage**: Do not use future observations (backward filling, interpolation, or future-derived statistics) to repair historical records.
5. **Validation & hygiene**: Use synthetic/licensed inputs only, keep synthetic data separate from `practice-data.csv`, verify at least 3 validation cases (`T01`, `T02`, `T03` + `T04`), and exclude credentials or personal data.

*(Note: The official task specification documents — `task-brief.pdf`, `learning-guide.pdf`, and `submission-checklist.pdf` — were provided externally with the assignment prompt and are not bundled inside this repository.)*

### Additional Engineering Validation Assumptions (Not Explicit in PDFs)
1. **Strict ISO calendar date format (`YYYY-MM-DD`)**: `data-dictionary.csv` lists `2026-01-01` with meaning `ISO date/time`. Because `practice-data.csv` represents daily demand observations, `src/data_validator.py` enforces strict `YYYY-MM-DD` date strings and rejects unparseable or invalid calendar dates (e.g., `2026-02-30`) rather than coercing them to `NaT`.
2. **Unique `(sku, date)` composite key**: Daily SKU demand series are assumed to have at most one observation per `(sku, date)`. Duplicate `(sku, date)` keys raise `DuplicateKeyError` instead of arbitrarily dropping or aggregating rows.
3. **Integer non-negative `units`**: `units` is validated as whole non-negative integers (`>= 0`), consistent with unit demand counts (`15` to `41` in `practice-data.csv`). Fractional or negative demand values raise `InvalidDomainValueError`.
4. **Binary `promotion` indicator (`0` or `1`)**: `promotion` is validated against `{0, 1}` based on `data-dictionary.csv` (`0`) and observed values in `practice-data.csv`. If future datasets introduce multi-level promo codes, this check can be relaxed in `src/data_validator.py`.
5. **No leading/trailing whitespace in `sku`**: SKU strings must be non-empty after stripping and free of surrounding whitespace so `'SKU-01'` and `'SKU-01 '` are never treated as distinct products.
6. **Fail-fast rejection of missing values and empty files**: Rather than silently dropping rows with `NaN` or writing empty clean outputs for empty inputs, `validate_dataframe()` raises `MissingValuesError` or `EmptyDatasetError`.

---

## 2. Why Missing Values and Gaps Are Never Silently Replaced

1. **Preserving data integrity**: Silently dropping or overwriting invalid/missing rows hides upstream ingestion defects and corrupts downstream inventory or demand metrics.
2. **Why `output/clean_series.csv` is not artificially modified**: `practice-data.csv` contains 160 valid records with continuous daily observations inside each SKU's observed window:
   - `SKU-01`: `2026-01-01` to `2026-02-23` (54 records, 0 gaps)
   - `SKU-02`: `2026-01-01` to `2026-02-22` (53 records, 0 gaps)
   - `SKU-03`: `2026-01-01` to `2026-02-22` (53 records, 0 gaps)
   Notice that `SKU-02` and `SKU-03` end on `2026-02-22`, one day before `SKU-01` (`2026-02-23`). Because gap detection operates independently per SKU within each SKU's observed `[min_date, max_date]` range, `2026-02-23` is **not** manufactured as a missing row for `SKU-02` or `SKU-03`.

---

## 3. Gap Detection vs. Imputation (Leakage Prevention)

| Aspect | Gap Detection (Implemented Here) | Value Imputation (Explicitly Prohibited) |
| :--- | :--- | :--- |
| **Purpose** | Audit calendar continuity per SKU and surface missing dates | Fill or overwrite missing target/feature values |
| **Data inspected** | Observed calendar timestamps (`date`) grouped by `sku` | Historical and/or future `units` and `promotion` values |
| **Output artifact** | Separate audit file (`output/gap_report.csv`) | Modifies or inserts rows into the modeling series |
| **Leakage risk** | Zero demand leakage — never reads or alters `units` | Backward fill, linear interpolation, or global mean uses future demand to rewrite history |

If downstream forecasting models later require a dense daily grid, explicit forward-only or model-based missingness handling (e.g., missingness flags or causal imputation inside cross-validation folds) should be decided at modeling time, never during raw time-series preparation.

---

## 4. Known Limitations

1. **Daily granularity only**: `detect_daily_gaps` assumes daily frequency (`1 day` step). Sub-daily timestamps or weekly/monthly series would require configurable frequency support.
2. **Internal gaps only**: Calendar continuity is checked strictly within each SKU's observed `[observed_start_date, observed_end_date]` window. Leading absences (before a SKU's first observation) or trailing absences (after its last observation, such as `2026-02-23` for `SKU-02` and `SKU-03`) are not flagged as gaps because without external product lifecycle metadata it cannot be assumed the SKU was active on those dates.
3. **Strict domain validation**: Non-integer `units` (e.g., fractional weights) or non-binary `promotion` levels (e.g., discount percentages) will be rejected unless the validator rules in `src/data_validator.py` are updated.
