"""Automated test suite for Swynex Task 01 time-series preparation pipeline."""

from __future__ import annotations

from pathlib import Path
import sys
import pandas as pd
import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.data_loader import EmptyInputFileError, load_csv
from src.data_validator import (
    DuplicateKeyError,
    EmptyDatasetError,
    InvalidDateError,
    InvalidDomainValueError,
    InvalidSkuError,
    MissingColumnsError,
    MissingValuesError,
    validate_dataframe,
)
from src.gap_detector import detect_daily_gaps
from src.main import run_pipeline
from src.time_series_processor import sort_time_series, verify_record_preservation


PRACTICE_INPUT = PROJECT_ROOT / "data" / "raw" / "practice-data.csv"


def test_successful_csv_loading() -> None:
    df = load_csv(PRACTICE_INPUT)
    assert len(df) == 160
    assert list(df.columns) == ["date", "sku", "units", "promotion"]
    assert pd.api.types.is_string_dtype(df["sku"])


def test_missing_file_raises_clear_error(tmp_path: Path) -> None:
    missing = tmp_path / "does_not_exist.csv"
    with pytest.raises(FileNotFoundError, match="Input file not found"):
        load_csv(missing)


def test_zero_byte_file_raises_empty_input_error(tmp_path: Path) -> None:
    empty_file = tmp_path / "zero_bytes.csv"
    empty_file.write_text("", encoding="utf-8")
    with pytest.raises(EmptyInputFileError):
        load_csv(empty_file)


def test_correct_date_parsing_and_invalid_date_rejection() -> None:
    raw = load_csv(PRACTICE_INPUT)
    validated, report = validate_dataframe(raw)
    assert report.min_date == "2026-01-01"
    assert report.max_date == "2026-02-23"
    assert pd.api.types.is_datetime64_any_dtype(validated["_parsed_date"])

    bad_format_df = pd.DataFrame(
        [{"date": "01/02/2026", "sku": "SKU-01", "units": 10, "promotion": 0}]
    )
    with pytest.raises(InvalidDateError, match="ISO YYYY-MM-DD"):
        validate_dataframe(bad_format_df)

    bad_calendar_df = pd.DataFrame(
        [{"date": "2026-02-30", "sku": "SKU-01", "units": 10, "promotion": 0}]
    )
    with pytest.raises(InvalidDateError, match="Invalid calendar date"):
        validate_dataframe(bad_calendar_df)


def test_correct_sku_and_date_sorting() -> None:
    unsorted = pd.DataFrame(
        [
            {"date": "2026-01-03", "sku": "SKU-02", "units": 15, "promotion": 1},
            {"date": "2026-01-02", "sku": "SKU-01", "units": 20, "promotion": 0},
            {"date": "2026-01-01", "sku": "SKU-02", "units": 12, "promotion": 0},
            {"date": "2026-01-01", "sku": "SKU-01", "units": 18, "promotion": 1},
        ]
    )
    validated, _ = validate_dataframe(unsorted)
    sorted_df = sort_time_series(validated)

    expected_order = [
        ("SKU-01", "2026-01-01"),
        ("SKU-01", "2026-01-02"),
        ("SKU-02", "2026-01-01"),
        ("SKU-02", "2026-01-03"),
    ]
    actual_order = list(zip(sorted_df["sku"].tolist(), sorted_df["date"].tolist()))
    assert actual_order == expected_order


def test_no_duplicate_sku_date_and_duplicate_key_rejection() -> None:
    raw = load_csv(PRACTICE_INPUT)
    _, report = validate_dataframe(raw)
    assert report.duplicate_key_count == 0

    dup_df = pd.DataFrame(
        [
            {"date": "2026-01-01", "sku": "SKU-01", "units": 21, "promotion": 0},
            {"date": "2026-01-01", "sku": "SKU-01", "units": 25, "promotion": 1},
        ]
    )
    with pytest.raises(DuplicateKeyError, match="Duplicate \\(sku, date\\)"):
        validate_dataframe(dup_df)


def test_record_preservation_on_practice_dataset() -> None:
    raw = load_csv(PRACTICE_INPUT)
    validated, _ = validate_dataframe(raw)
    clean_df = sort_time_series(validated)

    assert verify_record_preservation(raw, clean_df) is True
    assert len(clean_df) == 160
    assert list(clean_df.columns) == ["date", "sku", "units", "promotion"]
    assert clean_df["units"].sum() == raw["units"].sum()
    assert clean_df["promotion"].sum() == raw["promotion"].sum()


def test_missing_date_detection_single_and_multi_day() -> None:
    synthetic = pd.DataFrame(
        [
            {"date": "2026-01-01", "sku": "SKU-01", "units": 10, "promotion": 0},
            # 2026-01-02 missing (1-day gap)
            {"date": "2026-01-03", "sku": "SKU-01", "units": 12, "promotion": 0},
            # 2026-01-04 and 2026-01-05 missing (2-day gap)
            {"date": "2026-01-06", "sku": "SKU-01", "units": 14, "promotion": 1},
        ]
    )
    result = detect_daily_gaps(synthetic)
    assert result.total_gaps == 3
    assert result.gaps_df["missing_date"].tolist() == [
        "2026-01-02",
        "2026-01-04",
        "2026-01-05",
    ]
    assert result.gaps_df["previous_observed_date"].tolist() == [
        "2026-01-01",
        "2026-01-03",
        "2026-01-03",
    ]
    assert result.gaps_df["next_observed_date"].tolist() == [
        "2026-01-03",
        "2026-01-06",
        "2026-01-06",
    ]


def test_independent_sku_gap_detection() -> None:
    # SKU-01 ends on 2026-01-05 with a gap on 2026-01-03.
    # SKU-02 ends on 2026-01-03 with continuous dates (must NOT report 01-04 or 01-05 missing).
    # SKU-03 has a single observation on 2026-01-10 (0 gaps).
    df = pd.DataFrame(
        [
            {"date": "2026-01-01", "sku": "SKU-01", "units": 10, "promotion": 0},
            {"date": "2026-01-02", "sku": "SKU-01", "units": 11, "promotion": 0},
            {"date": "2026-01-04", "sku": "SKU-01", "units": 13, "promotion": 0},
            {"date": "2026-01-05", "sku": "SKU-01", "units": 15, "promotion": 1},
            {"date": "2026-01-01", "sku": "SKU-02", "units": 20, "promotion": 0},
            {"date": "2026-01-02", "sku": "SKU-02", "units": 21, "promotion": 0},
            {"date": "2026-01-03", "sku": "SKU-02", "units": 22, "promotion": 0},
            {"date": "2026-01-10", "sku": "SKU-03", "units": 30, "promotion": 1},
        ]
    )
    result = detect_daily_gaps(df)
    assert result.total_gaps == 1
    assert result.gaps_df.iloc[0]["sku"] == "SKU-01"
    assert result.gaps_df.iloc[0]["missing_date"] == "2026-01-03"

    summary = result.sku_summary_df.set_index("sku")
    assert int(summary.loc["SKU-01", "missing_date_count"]) == 1
    assert int(summary.loc["SKU-02", "missing_date_count"]) == 0
    assert int(summary.loc["SKU-03", "missing_date_count"]) == 0


def test_empty_input_handling_and_single_observation() -> None:
    empty_df = pd.DataFrame(columns=["date", "sku", "units", "promotion"])
    with pytest.raises(EmptyDatasetError):
        validate_dataframe(empty_df)

    # Gap detector itself handles empty and single-row DataFrames gracefully.
    empty_gap_result = detect_daily_gaps(empty_df)
    assert empty_gap_result.total_gaps == 0
    assert empty_gap_result.to_report_df().iloc[0]["status"] == "EMPTY_INPUT"

    single_row_df = pd.DataFrame(
        [{"date": "2026-01-01", "sku": "SKU-01", "units": 10, "promotion": 0}]
    )
    single_gap_result = detect_daily_gaps(single_row_df)
    assert single_gap_result.total_gaps == 0
    assert single_gap_result.to_report_df().iloc[0]["status"] == "NO_GAPS_DETECTED"


def test_no_artificial_imputation_when_gaps_present(tmp_path: Path) -> None:
    input_csv = tmp_path / "gapped.csv"
    output_dir = tmp_path / "out"
    pd.DataFrame(
        [
            {"date": "2026-01-01", "sku": "SKU-01", "units": 10, "promotion": 0},
            {"date": "2026-01-03", "sku": "SKU-01", "units": 30, "promotion": 1},
        ]
    ).to_csv(input_csv, index=False)

    _, gap_result = run_pipeline(input_csv, output_dir)
    clean_df = pd.read_csv(output_dir / "clean_series.csv")
    gap_df = pd.read_csv(output_dir / "gap_report.csv")

    # Clean series must NOT fabricate a row for 2026-01-02 or alter units.
    assert len(clean_df) == 2
    assert clean_df["date"].tolist() == ["2026-01-01", "2026-01-03"]
    assert clean_df["units"].tolist() == [10, 30]
    # Gap report must accurately report 2026-01-02.
    assert gap_result.total_gaps == 1
    assert gap_df["missing_date"].tolist() == ["2026-01-02"]


def test_no_future_data_leakage() -> None:
    base_df = pd.DataFrame(
        [
            {"date": "2026-01-01", "sku": "SKU-01", "units": 10, "promotion": 0},
            {"date": "2026-01-03", "sku": "SKU-01", "units": 20, "promotion": 0},
            {"date": "2026-01-04", "sku": "SKU-01", "units": 25, "promotion": 1},
        ]
    )
    perturbed_future_df = pd.DataFrame(
        [
            {"date": "2026-01-01", "sku": "SKU-01", "units": 10, "promotion": 0},
            {"date": "2026-01-03", "sku": "SKU-01", "units": 9999, "promotion": 1},
            {"date": "2026-01-04", "sku": "SKU-01", "units": 8888, "promotion": 0},
        ]
    )
    val_base, _ = validate_dataframe(base_df)
    val_pert, _ = validate_dataframe(perturbed_future_df)
    clean_base = sort_time_series(val_base)
    clean_pert = sort_time_series(val_pert)

    # Historical row (2026-01-01) and detected gaps remain completely invariant to future values.
    assert clean_base.iloc[0].to_dict() == clean_pert.iloc[0].to_dict()
    gaps_base = detect_daily_gaps(clean_base).gaps_df
    gaps_pert = detect_daily_gaps(clean_pert).gaps_df
    assert gaps_base.equals(gaps_pert)


def test_additional_validation_constraints() -> None:
    with pytest.raises(MissingColumnsError):
        validate_dataframe(pd.DataFrame([{"date": "2026-01-01", "sku": "SKU-01"}]))

    with pytest.raises(MissingValuesError):
        validate_dataframe(
            pd.DataFrame([{"date": "2026-01-01", "sku": "SKU-01", "units": None, "promotion": 0}])
        )

    with pytest.raises(InvalidSkuError):
        validate_dataframe(
            pd.DataFrame([{"date": "2026-01-01", "sku": "   ", "units": 10, "promotion": 0}])
        )

    with pytest.raises(InvalidDomainValueError):
        validate_dataframe(
            pd.DataFrame([{"date": "2026-01-01", "sku": "SKU-01", "units": -5, "promotion": 0}])
        )

    with pytest.raises(InvalidDomainValueError):
        validate_dataframe(
            pd.DataFrame([{"date": "2026-01-01", "sku": "SKU-01", "units": 5, "promotion": 2}])
        )
