"""Pure, deterministic validation, quarantine, and deduplication transforms.

These helpers have zero Apache Beam or GCP dependency so they can be unit-tested
directly and reused across both batch and streaming pipelines.
"""

from __future__ import annotations

import math
from datetime import datetime, timezone
from typing import Any
from src.pipelines.schemas import (
    CMAPSS_COLUMNS,
    INFORMATIVE_SENSORS,
    PIPELINE_VERSION,
    REQUIRED_EVENT_FIELDS,
    VALIDATION_RANGES,
)


def parse_cmapss_line(
    line: str,
    source_file: str = "unknown",
    pipeline_version: str = PIPELINE_VERSION,
) -> tuple[dict[str, Any] | None, dict[str, Any] | None]:
    """Parse a single space-delimited C-MAPSS FD001 line.

    Returns (valid_record, error_record). Exactly one of the two is non-None.
    """
    now = datetime.now(timezone.utc)
    now_iso = now.isoformat().replace("+00:00", "Z")
    now_date = now.date().isoformat()
    stripped = line.strip()
    if not stripped:
        return None, {
            "source_type": "batch",
            "event_id": None,
            "machine_id": None,
            "error_reason": "empty_line",
            "raw_record": line,
            "pipeline_version": pipeline_version,
            "ingestion_timestamp": now_iso,
            "ingestion_date": now_date,
        }

    parts = stripped.split()
    if len(parts) != len(CMAPSS_COLUMNS):
        return None, {
            "source_type": "batch",
            "event_id": None,
            "machine_id": None,
            "error_reason": f"expected_{len(CMAPSS_COLUMNS)}_columns_got_{len(parts)}",
            "raw_record": stripped[:500],
            "pipeline_version": pipeline_version,
            "ingestion_timestamp": now_iso,
            "ingestion_date": now_date,
        }

    record: dict[str, Any] = {}
    try:
        record["unit_number"] = int(parts[0])
        record["cycle"] = int(parts[1])
        for col, raw_val in zip(CMAPSS_COLUMNS[2:], parts[2:]):
            val = float(raw_val)
            if math.isnan(val) or math.isinf(val):
                raise ValueError(f"non_finite_{col}")
            record[col] = val
    except ValueError as exc:
        return None, {
            "source_type": "batch",
            "event_id": None,
            "machine_id": None,
            "error_reason": f"type_parse_error:{exc}",
            "raw_record": stripped[:500],
            "pipeline_version": pipeline_version,
            "ingestion_timestamp": now_iso,
            "ingestion_date": now_date,
        }

    if record["unit_number"] <= 0:
        return None, {
            "source_type": "batch",
            "event_id": None,
            "machine_id": None,
            "error_reason": "invalid_unit_number",
            "raw_record": stripped[:500],
            "pipeline_version": pipeline_version,
            "ingestion_timestamp": now_iso,
            "ingestion_date": now_date,
        }

    machine_id = f"engine_{record['unit_number']:03d}"
    event_id = f"{machine_id}_cycle_{record['cycle']}"
    record["machine_id"] = machine_id
    record["event_id"] = event_id
    record["source_file"] = source_file
    record["pipeline_version"] = pipeline_version
    record["processing_status"] = "VALID"
    record["ingestion_timestamp"] = now_iso
    record["ingestion_date"] = now_date

    error_reason = validate_telemetry_ranges(record)
    if error_reason is not None:
        return None, {
            "source_type": "batch",
            "event_id": event_id,
            "machine_id": machine_id,
            "error_reason": error_reason,
            "raw_record": stripped[:500],
            "pipeline_version": pipeline_version,
            "ingestion_timestamp": now_iso,
            "ingestion_date": now_date,
        }

    return record, None


def validate_telemetry_ranges(record: dict[str, Any]) -> str | None:
    """Return an error reason string if any field falls outside configured ranges."""
    for col, (low, high) in VALIDATION_RANGES.items():
        if col not in record or record[col] is None:
            continue
        val = record[col]
        if not isinstance(val, (int, float)) or math.isnan(val) or math.isinf(val):
            return f"non_numeric_or_nan:{col}"
        if val < low or val > high:
            return f"out_of_range:{col}={val}"
    return None


def validate_stream_event(event: dict[str, Any]) -> tuple[bool, str | None]:
    """Validate an incoming Pub/Sub telemetry event dict.

    Enforces required fields, forbids leaked RUL labels, and validates sensor ranges.
    """
    if not isinstance(event, dict):
        return False, "payload_not_object"

    for field in REQUIRED_EVENT_FIELDS:
        if field not in event or event[field] in (None, ""):
            return False, f"missing_required_field:{field}"

    # Leakage guard: inference events must never carry ground-truth RUL labels
    if "rul" in event or "RUL" in event or "rul_capped" in event:
        return False, "forbidden_target_label_in_event"

    cycle = event.get("cycle")
    if not isinstance(cycle, int) or isinstance(cycle, bool) or cycle <= 0:
        return False, "invalid_cycle"

    range_err = validate_telemetry_ranges(event)
    if range_err is not None:
        return False, range_err

    return True, None


def to_silver_record(record: dict[str, Any]) -> dict[str, Any]:
    """Project a validated Bronze record to the Silver schema (informative sensors)."""
    keep = [
        "event_id", "machine_id", "unit_number", "cycle",
        "op_setting_1", "op_setting_2", "op_setting_3",
        *INFORMATIVE_SENSORS,
        "source_file", "pipeline_version", "ingestion_timestamp", "ingestion_date",
    ]
    return {k: record.get(k) for k in keep}


def deduplicate_by_event_id(records: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], int]:
    """Deterministically deduplicate records by event_id, keeping first occurrence."""
    seen: set[str] = set()
    unique: list[dict[str, Any]] = []
    duplicates = 0
    for rec in records:
        eid = rec.get("event_id")
        if not eid:
            continue
        if eid in seen:
            duplicates += 1
            continue
        seen.add(eid)
        unique.append(rec)
    return unique, duplicates
