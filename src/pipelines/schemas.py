"""Canonical schema definitions and validation rules for NASA C-MAPSS FD001."""

from __future__ import annotations

OP_SETTING_COLS: list[str] = [f"op_setting_{i}" for i in range(1, 4)]
SENSOR_COLS: list[str] = [f"sensor_{i}" for i in range(1, 22)]
CMAPSS_COLUMNS: list[str] = ["unit_number", "cycle", *OP_SETTING_COLS, *SENSOR_COLS]

# Sensors known to vary in FD001 (constant/near-constant sensors dropped in Silver/features)
INFORMATIVE_SENSORS: list[str] = [
    "sensor_2", "sensor_3", "sensor_4", "sensor_7", "sensor_8",
    "sensor_9", "sensor_11", "sensor_12", "sensor_13", "sensor_14",
    "sensor_15", "sensor_17", "sensor_20", "sensor_21",
]

# Permissive numeric validation ranges (flags corrupt/NaN/infinite or extreme outliers)
VALIDATION_RANGES: dict[str, tuple[float, float]] = {
    "cycle": (1, 10000),
    "op_setting_1": (-1.0, 100.0),
    "op_setting_2": (-1.0, 10.0),
    "op_setting_3": (0.0, 200.0),
    **{s: (-1000.0, 20000.0) for s in SENSOR_COLS},
}

REQUIRED_EVENT_FIELDS: tuple[str, ...] = (
    "event_id",
    "event_timestamp",
    "machine_id",
    "cycle",
    "schema_version",
)

STREAM_SCHEMA_VERSION = "1.0"
PIPELINE_VERSION = "1.0.0"
