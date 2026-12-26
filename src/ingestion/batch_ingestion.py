"""Local/batch ingestion parser for NASA C-MAPSS FD001 files."""

from __future__ import annotations

import argparse
import time
from pathlib import Path
from typing import Any
import pandas as pd

from src.pipelines.schemas import PIPELINE_VERSION
from src.pipelines.transforms import deduplicate_by_event_id, parse_cmapss_line
from src.monitoring.pipeline_metrics import build_pipeline_metrics


def ingest_cmapss_file(
    file_path: Path,
    pipeline_version: str = PIPELINE_VERSION,
) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, Any]]:
    """Read a raw FD001 file, validate rows, quarantine errors, and return metrics."""
    start = time.monotonic()
    valid_records: list[dict[str, Any]] = []
    error_records: list[dict[str, Any]] = []

    raw_lines = file_path.read_text(encoding="utf-8").splitlines()
    for line in raw_lines:
        valid, err = parse_cmapss_line(
            line,
            source_file=file_path.name,
            pipeline_version=pipeline_version,
        )
        if valid is not None:
            valid_records.append(valid)
        elif err is not None:
            error_records.append(err)

    deduped, dup_count = deduplicate_by_event_id(valid_records)
    duration = time.monotonic() - start

    metrics = build_pipeline_metrics(
        pipeline_name="batch_ingestion",
        pipeline_version=pipeline_version,
        rows_received=len(raw_lines),
        rows_processed=len(deduped),
        rows_invalid=len(error_records),
        rows_duplicate=dup_count,
        duration_seconds=duration,
        status="SUCCEEDED",
    )
    return pd.DataFrame(deduped), pd.DataFrame(error_records), metrics


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Validate and inspect a C-MAPSS FD001 file.")
    parser.add_argument("--input", type=Path, required=True)
    args = parser.parse_args()
    df_valid, df_err, run_metrics = ingest_cmapss_file(args.input)
    print(f"Valid rows: {len(df_valid)} | Invalid rows: {len(df_err)}")
    print(f"Metrics: {run_metrics}")
