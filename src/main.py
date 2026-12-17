"""Main entry point for the Swynex Task 01 time-series preparation pipeline."""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
from pathlib import Path
import sys

# Ensure project root is importable when invoked as `python src/main.py`.
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.data_loader import load_csv
from src.data_validator import ValidationReport, validate_dataframe
from src.gap_detector import GapDetectionResult, detect_daily_gaps
from src.time_series_processor import sort_time_series, verify_record_preservation


def to_display_path(file_path: Path) -> str:
    """Return a portable POSIX path relative to PROJECT_ROOT when applicable."""
    try:
        return file_path.resolve().relative_to(PROJECT_ROOT.resolve()).as_posix()
    except ValueError:
        return file_path.as_posix()


def compute_sha256(file_path: Path) -> str:
    """Return the SHA-256 hex digest of ``file_path``."""
    digest = hashlib.sha256()
    with file_path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def format_quality_report(
    input_path: Path,
    input_sha256: str,
    validation_report: ValidationReport,
    gap_result: GapDetectionResult,
    clean_series_path: Path,
    gap_report_path: Path,
) -> str:
    """Format a human-readable data quality and audit report."""
    lines = [
        "SWYNEX ML ENGINEER INTERNSHIP - TASK 01: PREPARE TIME SERIES",
        "DATA QUALITY & PIPELINE EXECUTION REPORT",
        "=" * 72,
        f"Generated (UTC)         : {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')}",
        f"Input file              : {to_display_path(input_path)}",
        f"Input SHA-256           : {input_sha256}",
        f"Clean series output     : {to_display_path(clean_series_path)}",
        f"Gap report output       : {to_display_path(gap_report_path)}",
        "",
        "1. DATASET SUMMARY & VALIDATION",
        "-" * 72,
        f"Record count            : {validation_report.row_count}",
        f"Columns                 : {', '.join(validation_report.column_names)}",
        f"Distinct SKUs           : {', '.join(validation_report.distinct_skus)}",
        f"Overall date range      : {validation_report.min_date} to {validation_report.max_date}",
        f"Missing values per col  : {validation_report.missing_value_counts}",
        f"Duplicate (sku, date)   : {validation_report.duplicate_key_count}",
        f"Units range             : {validation_report.units_min} to {validation_report.units_max}",
        f"Promotion values        : {list(validation_report.promotion_values)}",
        "Record preservation     : VERIFIED (output records match input exactly)",
        "",
        "2. PER-SKU CONTINUITY & GAP DETECTION",
        "-" * 72,
        f"Total detected gaps     : {gap_result.total_gaps}",
    ]

    for _, row in gap_result.sku_summary_df.iterrows():
        lines.append(
            f"  - {row['sku']}: records={row['observed_records']}, "
            f"range={row['observed_start_date']}..{row['observed_end_date']}, "
            f"expected_days={row['expected_calendar_days']}, "
            f"missing_dates={row['missing_date_count']}"
        )

    if gap_result.total_gaps > 0:
        lines.append("")
        lines.append("Detected missing dates:")
        for _, gap in gap_result.gaps_df.iterrows():
            lines.append(
                f"  - {gap['sku']}: missing {gap['missing_date']} "
                f"(between {gap['previous_observed_date']} and {gap['next_observed_date']})"
            )
    else:
        lines.append("Gap detection outcome   : Zero detected gaps across all SKUs.")

    lines.extend(
        [
            "",
            "3. DATA LEAKAGE PREVENTION GUARANTEE",
            "-" * 72,
            "- Sorting performed strictly by (sku ascending, date ascending).",
            "- Gap detection inspects calendar continuity per SKU independently.",
            "- No future demand values were used to repair or impute historical rows.",
            "- No synthetic rows were injected into clean_series.csv.",
            "=" * 72,
        ]
    )
    return "\n".join(lines) + "\n"


def run_pipeline(input_path: Path, output_dir: Path) -> tuple[ValidationReport, GapDetectionResult]:
    """Execute load, validate, sort, preserve-check, gap-detect, and export steps."""
    raw_df = load_csv(input_path)
    validated_df, validation_report = validate_dataframe(raw_df)
    clean_df = sort_time_series(validated_df)
    verify_record_preservation(raw_df, clean_df)
    gap_result = detect_daily_gaps(clean_df)

    output_dir.mkdir(parents=True, exist_ok=True)
    clean_series_path = output_dir / "clean_series.csv"
    gap_report_path = output_dir / "gap_report.csv"
    quality_report_path = output_dir / "data_quality_report.txt"

    clean_df.to_csv(clean_series_path, index=False)
    gap_result.to_report_df().to_csv(gap_report_path, index=False)

    report_text = format_quality_report(
        input_path=input_path,
        input_sha256=compute_sha256(input_path),
        validation_report=validation_report,
        gap_result=gap_result,
        clean_series_path=clean_series_path,
        gap_report_path=gap_report_path,
    )
    quality_report_path.write_text(report_text, encoding="utf-8")
    return validation_report, gap_result


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Parse CLI arguments for the pipeline."""
    parser = argparse.ArgumentParser(
        description="Swynex Task 01: Sort time series by SKU/date and detect calendar gaps."
    )
    parser.add_argument(
        "--input",
        type=Path,
        default=PROJECT_ROOT / "data" / "raw" / "practice-data.csv",
        help="Path to input CSV file (default: data/raw/practice-data.csv).",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=PROJECT_ROOT / "output",
        help="Directory for output artifacts (default: output/).",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    """CLI entry point returning 0 on success or 1 on validation/input error."""
    args = parse_args(argv)
    try:
        validation_report, gap_result = run_pipeline(args.input, args.output_dir)
    except Exception as exc:
        print(f"PIPELINE ERROR [{type(exc).__name__}]: {exc}", file=sys.stderr)
        return 1

    print(
        f"Pipeline succeeded: {validation_report.row_count} records processed across "
        f"{len(validation_report.distinct_skus)} SKUs "
        f"({validation_report.min_date} to {validation_report.max_date}). "
        f"Detected gaps: {gap_result.total_gaps}."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
