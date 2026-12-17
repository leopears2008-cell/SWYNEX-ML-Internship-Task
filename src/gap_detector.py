"""Per-SKU daily calendar gap detection without future-value imputation."""

from __future__ import annotations

from dataclasses import dataclass
import pandas as pd


GAP_REPORT_COLUMNS: tuple[str, ...] = (
    "sku",
    "missing_date",
    "previous_observed_date",
    "next_observed_date",
    "observed_start_date",
    "observed_end_date",
    "missing_days_in_gap",
    "status",
)

SKU_SUMMARY_COLUMNS: tuple[str, ...] = (
    "sku",
    "observed_records",
    "observed_start_date",
    "observed_end_date",
    "expected_calendar_days",
    "missing_date_count",
)


@dataclass(frozen=True)
class GapDetectionResult:
    """Structured result of independent per-SKU daily gap detection."""

    gaps_df: pd.DataFrame
    sku_summary_df: pd.DataFrame
    total_gaps: int

    def to_report_df(self) -> pd.DataFrame:
        """Build the CSV-ready gap report DataFrame.

        If missing dates exist, returns one row per missing date. If zero gaps
        exist across all SKUs, explicitly emits one ``NO_GAPS_DETECTED`` row per
        SKU so the report explicitly documents zero detected gaps. If the input
        was empty, returns a single ``EMPTY_INPUT`` status row.
        """
        if len(self.gaps_df) > 0:
            return self.gaps_df.copy()

        if len(self.sku_summary_df) == 0:
            return pd.DataFrame(
                [
                    {
                        "sku": "NONE",
                        "missing_date": "NONE",
                        "previous_observed_date": "",
                        "next_observed_date": "",
                        "observed_start_date": "",
                        "observed_end_date": "",
                        "missing_days_in_gap": 0,
                        "status": "EMPTY_INPUT",
                    }
                ],
                columns=list(GAP_REPORT_COLUMNS),
            )

        rows = [
            {
                "sku": row["sku"],
                "missing_date": "NONE",
                "previous_observed_date": "",
                "next_observed_date": "",
                "observed_start_date": row["observed_start_date"],
                "observed_end_date": row["observed_end_date"],
                "missing_days_in_gap": 0,
                "status": "NO_GAPS_DETECTED",
            }
            for _, row in self.sku_summary_df.iterrows()
        ]
        return pd.DataFrame(rows, columns=list(GAP_REPORT_COLUMNS))


def detect_daily_gaps(df: pd.DataFrame) -> GapDetectionResult:
    """Detect missing calendar dates independently for each SKU.

    This algorithm inspects only calendar timestamps (``date``) per ``sku``
    within each SKU's own ``[min_date, max_date]`` range. It never inspects,
    interpolates, backfills, or fabricates ``units`` or ``promotion`` values.

    Args:
        df: DataFrame containing at least ``sku`` and ``date`` columns. May be
            empty or contain single-observation SKUs.

    Returns:
        ``GapDetectionResult`` containing per-missing-date rows, per-SKU
        continuity summaries, and total missing-date count.
    """
    if df is None or len(df) == 0:
        return GapDetectionResult(
            gaps_df=pd.DataFrame(columns=list(GAP_REPORT_COLUMNS)),
            sku_summary_df=pd.DataFrame(columns=list(SKU_SUMMARY_COLUMNS)),
            total_gaps=0,
        )

    working = df[["sku", "date"]].copy()
    working["sku"] = working["sku"].astype(str)
    working["_parsed_date"] = pd.to_datetime(
        working["date"], format="%Y-%m-%d", errors="raise"
    )

    gap_rows: list[dict[str, object]] = []
    summary_rows: list[dict[str, object]] = []

    for sku in sorted(working["sku"].unique().tolist()):
        sku_dates = (
            working.loc[working["sku"] == sku, "_parsed_date"]
            .drop_duplicates()
            .sort_values()
            .reset_index(drop=True)
        )
        observed_count = len(sku_dates)
        start_date = sku_dates.iloc[0]
        end_date = sku_dates.iloc[-1]
        expected_days = (end_date - start_date).days + 1

        sku_missing_count = 0
        # Compare consecutive observed dates purely on calendar continuity.
        for idx in range(1, observed_count):
            prev_date = sku_dates.iloc[idx - 1]
            next_date = sku_dates.iloc[idx]
            delta_days = (next_date - prev_date).days
            if delta_days > 1:
                gap_len = delta_days - 1
                sku_missing_count += gap_len
                for offset in range(1, delta_days):
                    missing_dt = prev_date + pd.Timedelta(days=offset)
                    gap_rows.append(
                        {
                            "sku": sku,
                            "missing_date": missing_dt.strftime("%Y-%m-%d"),
                            "previous_observed_date": prev_date.strftime("%Y-%m-%d"),
                            "next_observed_date": next_date.strftime("%Y-%m-%d"),
                            "observed_start_date": start_date.strftime("%Y-%m-%d"),
                            "observed_end_date": end_date.strftime("%Y-%m-%d"),
                            "missing_days_in_gap": gap_len,
                            "status": "MISSING_DATE",
                        }
                    )

        summary_rows.append(
            {
                "sku": sku,
                "observed_records": observed_count,
                "observed_start_date": start_date.strftime("%Y-%m-%d"),
                "observed_end_date": end_date.strftime("%Y-%m-%d"),
                "expected_calendar_days": expected_days,
                "missing_date_count": sku_missing_count,
            }
        )

    gaps_df = pd.DataFrame(gap_rows, columns=list(GAP_REPORT_COLUMNS))
    summary_df = pd.DataFrame(summary_rows, columns=list(SKU_SUMMARY_COLUMNS))
    return GapDetectionResult(
        gaps_df=gaps_df,
        sku_summary_df=summary_df,
        total_gaps=len(gaps_df),
    )
