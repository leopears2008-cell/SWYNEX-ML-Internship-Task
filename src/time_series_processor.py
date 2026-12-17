"""Time-series sorting and record-preservation verification."""

from __future__ import annotations

import pandas as pd
from src.data_validator import REQUIRED_COLUMNS


def sort_time_series(validated_df: pd.DataFrame) -> pd.DataFrame:
    """Sort validated records by ``sku`` ascending, then ``date`` ascending.

    Preserves the original column names and exact ``units`` / ``promotion``
    values without imputing or fabricating any missing dates.

    Args:
        validated_df: DataFrame returned by ``validate_dataframe``.

    Returns:
        Sorted DataFrame containing the exact original columns in original order.
    """
    working = validated_df.copy()
    if "_parsed_date" not in working.columns:
        working["_parsed_date"] = pd.to_datetime(
            working["date"], format="%Y-%m-%d", errors="raise"
        )

    sorted_df = (
        working.sort_values(
            by=["sku", "_parsed_date"],
            ascending=[True, True],
            kind="mergesort",
        )
        .drop(columns=["_parsed_date"])
        .reset_index(drop=True)
    )

    # Preserve original column ordering (required columns first, then any extra if present).
    ordered_cols = [c for c in REQUIRED_COLUMNS if c in sorted_df.columns] + [
        c for c in sorted_df.columns if c not in REQUIRED_COLUMNS
    ]
    return sorted_df[ordered_cols]


def verify_record_preservation(
    original_df: pd.DataFrame, sorted_df: pd.DataFrame
) -> bool:
    """Verify that sorting preserved every input record without modification.

    Args:
        original_df: Input DataFrame prior to sorting.
        sorted_df: Output DataFrame after sorting.

    Returns:
        ``True`` if row counts and multiset of records match exactly.

    Raises:
        AssertionError: If record count or record values differ.
    """
    if len(original_df) != len(sorted_df):
        raise AssertionError(
            f"Record count mismatch: input={len(original_df)}, output={len(sorted_df)}."
        )

    cols = list(REQUIRED_COLUMNS)
    orig_norm = original_df[cols].copy()
    sort_norm = sorted_df[cols].copy()

    orig_norm["sku"] = orig_norm["sku"].astype(str)
    sort_norm["sku"] = sort_norm["sku"].astype(str)
    orig_norm["date"] = orig_norm["date"].astype(str)
    sort_norm["date"] = sort_norm["date"].astype(str)
    orig_norm["units"] = orig_norm["units"].astype("int64")
    sort_norm["units"] = sort_norm["units"].astype("int64")
    orig_norm["promotion"] = orig_norm["promotion"].astype("int64")
    sort_norm["promotion"] = sort_norm["promotion"].astype("int64")

    orig_sorted = orig_norm.sort_values(by=["sku", "date"]).reset_index(drop=True)
    sort_sorted = sort_norm.sort_values(by=["sku", "date"]).reset_index(drop=True)

    if not orig_sorted.equals(sort_sorted):
        raise AssertionError("Sorted output records do not exactly match original input records.")

    return True
