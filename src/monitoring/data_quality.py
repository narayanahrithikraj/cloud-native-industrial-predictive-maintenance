"""Data quality checks and summary reporting."""

from __future__ import annotations

from typing import Any
import pandas as pd


def compute_quality_report(df: pd.DataFrame, key_col: str = "event_id") -> dict[str, Any]:
    """Compute row count, null counts, and duplicate key counts."""
    if df.empty:
        return {
            "row_count": 0,
            "duplicate_key_count": 0,
            "null_counts": {},
            "total_nulls": 0,
        }

    null_counts = {col: int(cnt) for col, cnt in df.isna().sum().items() if cnt > 0}
    dup_count = int(df.duplicated(subset=[key_col]).sum()) if key_col in df.columns else 0
    return {
        "row_count": int(len(df)),
        "duplicate_key_count": dup_count,
        "null_counts": null_counts,
        "total_nulls": int(sum(null_counts.values())),
    }
