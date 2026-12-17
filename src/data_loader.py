"""CSV loading utilities with strict preservation of text identifiers."""

from __future__ import annotations

from pathlib import Path
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def _display_path(path: Path) -> str:
    """Return a project-relative POSIX path when inside PROJECT_ROOT, else POSIX path."""
    try:
        return path.resolve().relative_to(PROJECT_ROOT.resolve()).as_posix()
    except ValueError:
        return path.as_posix()


class DataLoadError(Exception):
    """Raised when an input file cannot be found or parsed as CSV."""


class EmptyInputFileError(DataLoadError):
    """Raised when an input CSV file is completely empty (0 bytes) or has no header."""


def load_csv(file_path: str | Path) -> pd.DataFrame:
    """Load a CSV file into a pandas DataFrame while preserving ``sku`` as text.

    Args:
        file_path: Path to the input CSV file.

    Returns:
        Raw DataFrame loaded from ``file_path``.

    Raises:
        FileNotFoundError: If ``file_path`` does not exist or is not a file.
        EmptyInputFileError: If the file is empty or contains no CSV header.
        DataLoadError: If CSV parsing fails.
    """
    path = Path(file_path)
    display = _display_path(path)
    if not path.exists() or not path.is_file():
        raise FileNotFoundError(f"Input file not found: {display}")

    if path.stat().st_size == 0:
        raise EmptyInputFileError(f"Input file is empty (0 bytes): {display}")

    try:
        df = pd.read_csv(
            path,
            dtype={"sku": "string"},
            keep_default_na=True,
        )
    except pd.errors.EmptyDataError as exc:
        raise EmptyInputFileError(f"Input CSV has no header or data: {display}") from exc
    except Exception as exc:
        raise DataLoadError(f"Failed to read CSV file '{display}': {exc}") from exc

    return df
