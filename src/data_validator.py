"""Input schema, type, missing-value, and constraint validation."""

from __future__ import annotations

from dataclasses import dataclass
import re
import pandas as pd


REQUIRED_COLUMNS: tuple[str, ...] = ("date", "sku", "units", "promotion")
ISO_DATE_PATTERN = re.compile(r"^\d{4}-\d{2}-\d{2}$")


class ValidationError(ValueError):
    """Base exception raised when input data fails validation."""


class MissingColumnsError(ValidationError):
    """Raised when one or more required columns are missing."""


class EmptyDatasetError(ValidationError):
    """Raised when the loaded dataset contains zero rows."""


class MissingValuesError(ValidationError):
    """Raised when required columns contain null or blank values."""


class InvalidDateError(ValidationError):
    """Raised when date values cannot be parsed cleanly."""


class InvalidSkuError(ValidationError):
    """Raised when SKU identifiers are blank or invalid."""


class DuplicateKeyError(ValidationError):
    """Raised when duplicate (sku, date) combinations exist."""


class InvalidDomainValueError(ValidationError):
    """Raised when units or promotion values violate domain constraints."""


@dataclass(frozen=True)
class ValidationReport:
    """Summary of validation checks executed on an input DataFrame."""

    row_count: int
    column_names: tuple[str, ...]
    missing_value_counts: dict[str, int]
    duplicate_key_count: int
    distinct_skus: tuple[str, ...]
    min_date: str
    max_date: str
    units_min: int
    units_max: int
    promotion_values: tuple[int, ...]


def validate_dataframe(df: pd.DataFrame) -> tuple[pd.DataFrame, ValidationReport]:
    """Validate required schema, types, missing values, keys, and domain values.

    This function never silently drops invalid records; any violation raises a
    specific ``ValidationError`` subclass with a diagnostic message.

    Args:
        df: Raw DataFrame loaded from CSV.

    Returns:
        A tuple ``(validated_df, report)`` where ``validated_df`` is a copy of
        ``df`` with normalized ``sku`` strings and parsed ``_parsed_date`` helper
        column (not written to final output), and ``report`` summarizes checks.
    """
    missing_cols = [col for col in REQUIRED_COLUMNS if col not in df.columns]
    if missing_cols:
        raise MissingColumnsError(
            f"Missing required column(s): {missing_cols}. "
            f"Expected columns: {list(REQUIRED_COLUMNS)}."
        )

    if len(df) == 0:
        raise EmptyDatasetError("Input dataset contains 0 records; cannot prepare time series.")

    working = df.copy()

    # 1. Check missing values before any parsing so nothing is silently coerced.
    null_counts = {col: int(working[col].isna().sum()) for col in REQUIRED_COLUMNS}
    cols_with_nulls = {k: v for k, v in null_counts.items() if v > 0}
    if cols_with_nulls:
        raise MissingValuesError(
            f"Missing (NaN/null) values detected in required columns: {cols_with_nulls}."
        )

    # 2. Validate SKU identifiers as non-empty text.
    sku_series = working["sku"].astype("string").str.strip()
    blank_sku_mask = sku_series == ""
    if blank_sku_mask.any():
        bad_rows = working.index[blank_sku_mask].tolist()
        raise InvalidSkuError(f"Blank SKU identifier(s) found at row index(es): {bad_rows}.")
    if (sku_series != working["sku"].astype("string")).any():
        raise InvalidSkuError("SKU values contain leading or trailing whitespace.")
    working["sku"] = sku_series

    # 3. Parse dates strictly as calendar dates without coercing invalid values silently.
    date_strings = working["date"].astype("string").str.strip()
    if (date_strings == "").any():
        raise InvalidDateError("Blank date string(s) detected.")
    if not date_strings.str.match(ISO_DATE_PATTERN).all():
        bad_dates = date_strings[~date_strings.str.match(ISO_DATE_PATTERN)].tolist()[:5]
        raise InvalidDateError(
            f"Date values must follow ISO YYYY-MM-DD format. Invalid sample(s): {bad_dates}."
        )
    try:
        parsed_dates = pd.to_datetime(date_strings, format="%Y-%m-%d", errors="raise")
    except Exception as exc:
        raise InvalidDateError(f"Invalid calendar date encountered: {exc}") from exc
    working["date"] = date_strings
    working["_parsed_date"] = parsed_dates

    # 4. Validate units: integer-valued and non-negative (no silent truncation).
    numeric_units = pd.to_numeric(working["units"], errors="coerce")
    if numeric_units.isna().any() or not (numeric_units % 1 == 0).all():
        raise InvalidDomainValueError("Column 'units' must contain whole integer values.")
    if (numeric_units < 0).any():
        bad_units = numeric_units[numeric_units < 0].tolist()[:5]
        raise InvalidDomainValueError(
            f"Column 'units' cannot contain negative values. Found: {bad_units}."
        )
    working["units"] = numeric_units.astype("int64")

    # 5. Validate promotion: binary indicator in {0, 1}.
    numeric_promo = pd.to_numeric(working["promotion"], errors="coerce")
    if numeric_promo.isna().any() or not numeric_promo.isin([0, 1]).all():
        bad_promos = working.loc[~numeric_promo.isin([0, 1]), "promotion"].tolist()[:5]
        raise InvalidDomainValueError(
            f"Column 'promotion' must contain binary values 0 or 1. Found: {bad_promos}."
        )
    working["promotion"] = numeric_promo.astype("int64")

    # 6. Check duplicate (sku, date) pairs.
    dup_mask = working.duplicated(subset=["sku", "_parsed_date"], keep=False)
    dup_count = int(dup_mask.sum())
    if dup_count > 0:
        sample_dups = (
            working.loc[dup_mask, ["sku", "date"]]
            .drop_duplicates()
            .to_dict(orient="records")[:5]
        )
        raise DuplicateKeyError(
            f"Duplicate (sku, date) combination(s) detected ({dup_count} conflicting rows). "
            f"Sample keys: {sample_dups}."
        )

    report = ValidationReport(
        row_count=len(working),
        column_names=tuple(df.columns.tolist()),
        missing_value_counts=null_counts,
        duplicate_key_count=0,
        distinct_skus=tuple(sorted(working["sku"].unique().tolist())),
        min_date=working["_parsed_date"].min().strftime("%Y-%m-%d"),
        max_date=working["_parsed_date"].max().strftime("%Y-%m-%d"),
        units_min=int(working["units"].min()),
        units_max=int(working["units"].max()),
        promotion_values=tuple(sorted(int(v) for v in working["promotion"].unique().tolist())),
    )
    return working, report
