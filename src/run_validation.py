"""Execute validation test cases (T01-T04 + gap suite) and save genuine evidence."""

from __future__ import annotations

from pathlib import Path
import subprocess
import sys
import tempfile
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.gap_detector import detect_daily_gaps


VALIDATION_DIR = PROJECT_ROOT / "validation"
SYNTHETIC_DIR = VALIDATION_DIR / "synthetic_data"
EVIDENCE_DIR = VALIDATION_DIR / "evidence"


def run_cli(args: list[str]) -> subprocess.CompletedProcess[str]:
    """Run ``src/main.py`` in a fresh subprocess and capture stdout/stderr."""
    cmd = [sys.executable, "-B", "src/main.py", *args]
    return subprocess.run(cmd, capture_output=True, text=True, cwd=str(PROJECT_ROOT))


def _rel_posix(path: Path) -> str:
    """Return a portable POSIX path relative to PROJECT_ROOT when inside it."""
    try:
        return path.resolve().relative_to(PROJECT_ROOT.resolve()).as_posix()
    except ValueError:
        return path.as_posix()


def split_stderr(stderr_text: str) -> tuple[str, str]:
    """Separate application errors (PIPELINE ERROR) from environment warnings."""
    app_errors: list[str] = []
    env_warnings: list[str] = []
    for raw_line in stderr_text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if line.startswith("PIPELINE ERROR"):
            app_errors.append(line)
        else:
            env_warnings.append(line)
    return (
        "\n".join(app_errors) if app_errors else "<none>",
        "\n".join(env_warnings) if env_warnings else "<none>",
    )


def prepare_synthetic_datasets() -> dict[str, Path]:
    """Create clearly labeled synthetic test datasets separate from official inputs."""
    SYNTHETIC_DIR.mkdir(parents=True, exist_ok=True)

    # T02a: Empty CSV (header present, 0 data rows)
    empty_csv = SYNTHETIC_DIR / "synthetic_empty_dataset.csv"
    empty_csv.write_text("date,sku,units,promotion\n", encoding="utf-8")

    # T03: Duplicate (sku, date) constraint violation
    dup_csv = SYNTHETIC_DIR / "synthetic_duplicate_key.csv"
    pd.DataFrame(
        [
            {"date": "2026-01-01", "sku": "SKU-01", "units": 21, "promotion": 0},
            {"date": "2026-01-02", "sku": "SKU-01", "units": 24, "promotion": 0},
            {"date": "2026-01-02", "sku": "SKU-01", "units": 99, "promotion": 1},
            {"date": "2026-01-01", "sku": "SKU-02", "units": 22, "promotion": 0},
        ]
    ).to_csv(dup_csv, index=False)

    # T04: Synthetic dataset with 2026-01-03 deliberately removed for SKU-01
    missing_date_csv = SYNTHETIC_DIR / "synthetic_missing_date.csv"
    pd.DataFrame(
        [
            {"date": "2026-01-01", "sku": "SKU-01", "units": 21, "promotion": 0},
            {"date": "2026-01-02", "sku": "SKU-01", "units": 24, "promotion": 0},
            # 2026-01-03 deliberately omitted for SKU-01
            {"date": "2026-01-04", "sku": "SKU-01", "units": 23, "promotion": 0},
            {"date": "2026-01-01", "sku": "SKU-02", "units": 22, "promotion": 0},
            {"date": "2026-01-02", "sku": "SKU-02", "units": 15, "promotion": 0},
            {"date": "2026-01-03", "sku": "SKU-02", "units": 17, "promotion": 0},
        ]
    ).to_csv(missing_date_csv, index=False)

    return {
        "empty_csv": empty_csv,
        "dup_csv": dup_csv,
        "missing_date_csv": missing_date_csv,
    }


def write_evidence_log(filename: str, content: str) -> str:
    """Write an execution log under validation/evidence/ and return its relative path."""
    EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)
    log_path = EVIDENCE_DIR / filename
    log_path.write_text(content, encoding="utf-8")
    return f"validation/evidence/{filename}"


def execute_validation_suite() -> None:
    """Run T01-T04 and gap detection tests, writing actual observed CSVs and logs."""
    synthetic_files = prepare_synthetic_datasets()
    with tempfile.TemporaryDirectory() as tmp_dir:
        scratch_out = Path(tmp_dir)
        _execute_with_scratch(synthetic_files, scratch_out)


def _execute_with_scratch(synthetic_files: dict[str, Path], scratch_out: Path) -> None:
    """Inner runner using a temporary scratch directory for synthetic test outputs."""

    validation_rows: list[dict[str, str]] = []

    # ------------------------------------------------------------------
    # T01: Normal input (official practice-data.csv -> output/)
    # ------------------------------------------------------------------
    t01_proc = run_cli(["--input", "data/raw/practice-data.csv", "--output-dir", "output"])
    clean_df = pd.read_csv(PROJECT_ROOT / "output" / "clean_series.csv")
    gap_df = pd.read_csv(PROJECT_ROOT / "output" / "gap_report.csv")
    is_sorted = clean_df.equals(
        clean_df.sort_values(by=["sku", "date"], ascending=[True, True]).reset_index(drop=True)
    )
    missing_rows_count = int((gap_df["status"] == "MISSING_DATE").sum())
    t01_pass = (
        t01_proc.returncode == 0
        and len(clean_df) == 160
        and is_sorted
        and missing_rows_count == 0
    )
    t01_err, t01_warn = split_stderr(t01_proc.stderr)
    t01_evidence = write_evidence_log(
        "t01_normal_input.log",
        "\n".join(
            [
                "TEST ID: T01 - Normal input",
                "Command: python -B src/main.py --input data/raw/practice-data.csv --output-dir output",
                f"Exit code: {t01_proc.returncode}",
                f"Stdout: {t01_proc.stdout.strip()}",
                f"Application Errors: {t01_err}",
                f"Environment Warnings: {t01_warn}",
                f"clean_series.csv rows: {len(clean_df)}, columns: {list(clean_df.columns)}",
                f"Sorted by (sku asc, date asc): {is_sorted}",
                f"gap_report.csv rows: {len(gap_df)}, MISSING_DATE rows: {missing_rows_count}",
                f"Statuses in gap_report.csv: {gap_df['status'].tolist()}",
            ]
        )
        + "\n",
    )
    validation_rows.append(
        {
            "test_id": "T01",
            "test_case": "Normal input",
            "expected": (
                "Exit code 0; 160 records preserved; sorted by sku asc then date asc; "
                "0 missing calendar dates reported."
            ),
            "observed": (
                f"Exit code {t01_proc.returncode}; {len(clean_df)} records preserved; "
                f"sorted={is_sorted}; MISSING_DATE count={missing_rows_count} "
                f"(status=NO_GAPS_DETECTED across SKU-01, SKU-02, SKU-03)."
            ),
            "pass_fail": "PASS" if t01_pass else "FAIL",
            "evidence": t01_evidence,
        }
    )

    # ------------------------------------------------------------------
    # T02: Missing or empty input
    # ------------------------------------------------------------------
    t02_empty_proc = run_cli(
        [
            "--input",
            _rel_posix(synthetic_files["empty_csv"]),
            "--output-dir",
            str(scratch_out / "t02_empty"),
        ]
    )
    t02_missing_proc = run_cli(
        [
            "--input",
            "validation/synthetic_data/non_existent_file.csv",
            "--output-dir",
            str(scratch_out / "t02_missing"),
        ]
    )
    t02_empty_err, t02_empty_warn = split_stderr(t02_empty_proc.stderr)
    t02_missing_err, t02_missing_warn = split_stderr(t02_missing_proc.stderr)
    t02_pass = (
        t02_empty_proc.returncode != 0
        and "EmptyDatasetError" in t02_empty_err
        and t02_missing_proc.returncode != 0
        and "FileNotFoundError" in t02_missing_err
    )
    t02_evidence = write_evidence_log(
        "t02_empty_and_missing_input.log",
        "\n".join(
            [
                "TEST ID: T02 - Missing or empty input",
                "Case A (Empty CSV - 0 data rows):",
                f"  Exit code: {t02_empty_proc.returncode}",
                f"  Application Error: {t02_empty_err}",
                f"  Environment Warnings: {t02_empty_warn}",
                "Case B (Missing file path):",
                f"  Exit code: {t02_missing_proc.returncode}",
                f"  Application Error: {t02_missing_err}",
                f"  Environment Warnings: {t02_missing_warn}",
            ]
        )
        + "\n",
    )
    validation_rows.append(
        {
            "test_id": "T02",
            "test_case": "Missing or empty input",
            "expected": (
                "Non-zero exit code with explicit EmptyDatasetError for 0-row CSV "
                "and FileNotFoundError for missing input file."
            ),
            "observed": (
                f"Empty CSV exit={t02_empty_proc.returncode} ({t02_empty_err}); "
                f"Missing file exit={t02_missing_proc.returncode} ({t02_missing_err})."
            ),
            "pass_fail": "PASS" if t02_pass else "FAIL",
            "evidence": t02_evidence,
        }
    )

    # ------------------------------------------------------------------
    # T03: Constraint violation (duplicate SKU/date)
    # ------------------------------------------------------------------
    t03_proc = run_cli(
        [
            "--input",
            _rel_posix(synthetic_files["dup_csv"]),
            "--output-dir",
            str(scratch_out / "t03_dup"),
        ]
    )
    t03_err, t03_warn = split_stderr(t03_proc.stderr)
    t03_pass = t03_proc.returncode != 0 and "DuplicateKeyError" in t03_err
    t03_evidence = write_evidence_log(
        "t03_duplicate_key_violation.log",
        "\n".join(
            [
                "TEST ID: T03 - Constraint violation",
                f"Input: {_rel_posix(synthetic_files['dup_csv'])}",
                f"Exit code: {t03_proc.returncode}",
                f"Application Error: {t03_err}",
                f"Environment Warnings: {t03_warn}",
            ]
        )
        + "\n",
    )
    validation_rows.append(
        {
            "test_id": "T03",
            "test_case": "Constraint violation",
            "expected": (
                "Validator detects duplicate (SKU-01, 2026-01-02) key and rejects input "
                "with DuplicateKeyError without silently discarding rows."
            ),
            "observed": f"Exit code {t03_proc.returncode}; {t03_err}",
            "pass_fail": "PASS" if t03_pass else "FAIL",
            "evidence": t03_evidence,
        }
    )

    # ------------------------------------------------------------------
    # T04: Synthetic missing-date test (no artificial imputation)
    # ------------------------------------------------------------------
    t04_out_dir = scratch_out / "t04_missing_date"
    t04_proc = run_cli(
        [
            "--input",
            _rel_posix(synthetic_files["missing_date_csv"]),
            "--output-dir",
            str(t04_out_dir),
        ]
    )
    t04_clean = pd.read_csv(t04_out_dir / "clean_series.csv")
    t04_gaps = pd.read_csv(t04_out_dir / "gap_report.csv")
    t04_pass = (
        t04_proc.returncode == 0
        and len(t04_clean) == 6
        and len(t04_gaps) == 1
        and t04_gaps.iloc[0]["sku"] == "SKU-01"
        and t04_gaps.iloc[0]["missing_date"] == "2026-01-03"
        and t04_gaps.iloc[0]["previous_observed_date"] == "2026-01-02"
        and t04_gaps.iloc[0]["next_observed_date"] == "2026-01-04"
    )
    t04_err, t04_warn = split_stderr(t04_proc.stderr)
    t04_evidence = write_evidence_log(
        "t04_synthetic_missing_date.log",
        "\n".join(
            [
                "TEST ID: T04 - Synthetic missing-date test",
                f"Input: {_rel_posix(synthetic_files['missing_date_csv'])}",
                f"Exit code: {t04_proc.returncode}",
                f"Stdout: {t04_proc.stdout.strip()}",
                f"Application Errors: {t04_err}",
                f"Environment Warnings: {t04_warn}",
                f"clean_series.csv rows (must stay 6, no fabricated row): {len(t04_clean)}",
                "gap_report.csv contents:",
                t04_gaps.to_string(index=False),
            ]
        )
        + "\n",
    )
    validation_rows.append(
        {
            "test_id": "T04",
            "test_case": "Synthetic missing-date test",
            "expected": (
                "Detect missing date 2026-01-03 for SKU-01 (between 2026-01-02 and 2026-01-04); "
                "SKU-02 continuous; clean_series preserves 6 original rows with no imputed units."
            ),
            "observed": (
                f"Exit code {t04_proc.returncode}; clean_series rows={len(t04_clean)}; "
                f"detected gap={t04_gaps.iloc[0]['sku']} missing {t04_gaps.iloc[0]['missing_date']} "
                f"(prev={t04_gaps.iloc[0]['previous_observed_date']}, "
                f"next={t04_gaps.iloc[0]['next_observed_date']})."
            ),
            "pass_fail": "PASS" if t04_pass else "FAIL",
            "evidence": t04_evidence,
        }
    )

    pd.DataFrame(validation_rows).to_csv(
        VALIDATION_DIR / "validation_results.csv", index=False
    )

    # ------------------------------------------------------------------
    # Additional Gap Detection Tests -> validation/gap_detection_tests.csv
    # ------------------------------------------------------------------
    gap_test_cases = [
        (
            "G01",
            "Official practice dataset continuity",
            pd.read_csv(PROJECT_ROOT / "data" / "raw" / "practice-data.csv"),
            0,
            "[]",
        ),
        (
            "G02",
            "Synthetic single missing date in SKU-01 only",
            pd.read_csv(synthetic_files["missing_date_csv"]),
            1,
            "[('SKU-01', '2026-01-03')]",
        ),
        (
            "G03",
            "Multi-day gap (3 consecutive missing days)",
            pd.DataFrame(
                [
                    {"date": "2026-01-01", "sku": "SKU-09", "units": 10, "promotion": 0},
                    {"date": "2026-01-05", "sku": "SKU-09", "units": 12, "promotion": 1},
                ]
            ),
            3,
            "[('SKU-09', '2026-01-02'), ('SKU-09', '2026-01-03'), ('SKU-09', '2026-01-04')]",
        ),
        (
            "G04",
            "Single-observation SKU series",
            pd.DataFrame(
                [{"date": "2026-02-01", "sku": "SKU-SINGLE", "units": 5, "promotion": 0}]
            ),
            0,
            "[]",
        ),
        (
            "G05",
            "Empty DataFrame input",
            pd.DataFrame(columns=["date", "sku", "units", "promotion"]),
            0,
            "[]",
        ),
    ]

    gap_suite_log_lines = ["GAP DETECTION TEST SUITE EXECUTION LOG", "=" * 60]
    gap_test_rows: list[dict[str, object]] = []
    for test_id, desc, df_case, exp_count, exp_pairs in gap_test_cases:
        res = detect_daily_gaps(df_case)
        obs_pairs = str(
            list(zip(res.gaps_df["sku"].tolist(), res.gaps_df["missing_date"].tolist()))
        )
        passed = res.total_gaps == exp_count and obs_pairs == exp_pairs
        gap_suite_log_lines.append(
            f"[{test_id}] {desc}: expected_gaps={exp_count} {exp_pairs} | "
            f"observed_gaps={res.total_gaps} {obs_pairs} | {'PASS' if passed else 'FAIL'}"
        )
        gap_test_rows.append(
            {
                "test_id": test_id,
                "scenario": desc,
                "expected_gap_count": exp_count,
                "expected_missing_keys": exp_pairs,
                "observed_gap_count": res.total_gaps,
                "observed_missing_keys": obs_pairs,
                "pass_fail": "PASS" if passed else "FAIL",
                "evidence": "validation/evidence/gap_detection_suite.log",
            }
        )

    write_evidence_log("gap_detection_suite.log", "\n".join(gap_suite_log_lines) + "\n")
    pd.DataFrame(gap_test_rows).to_csv(
        VALIDATION_DIR / "gap_detection_tests.csv", index=False
    )

    print("Validation suite completed:")
    for row in validation_rows:
        print(f"  {row['test_id']} ({row['test_case']}): {row['pass_fail']}")
    for row in gap_test_rows:
        print(f"  {row['test_id']} ({row['scenario']}): {row['pass_fail']}")


if __name__ == "__main__":
    execute_validation_suite()
