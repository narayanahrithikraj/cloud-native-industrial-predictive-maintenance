"""Structured pipeline execution metrics builder."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any


def build_pipeline_metrics(
    pipeline_name: str,
    pipeline_version: str,
    rows_received: int,
    rows_processed: int,
    rows_invalid: int,
    rows_duplicate: int,
    duration_seconds: float,
    status: str = "SUCCEEDED",
) -> dict[str, Any]:
    """Build a BigQuery-compatible pipeline_metrics row."""
    now = datetime.now(timezone.utc)
    return {
        "run_id": str(uuid.uuid4()),
        "pipeline_name": pipeline_name,
        "pipeline_version": pipeline_version,
        "rows_received": int(rows_received),
        "rows_processed": int(rows_processed),
        "rows_invalid": int(rows_invalid),
        "rows_duplicate": int(rows_duplicate),
        "duration_seconds": round(float(duration_seconds), 4),
        "status": status,
        "recorded_timestamp": now.isoformat().replace("+00:00", "Z"),
        "recorded_date": now.date().isoformat(),
    }
