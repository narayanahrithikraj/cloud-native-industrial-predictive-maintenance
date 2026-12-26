"""Leakage-free feature engineering and RUL target construction for C-MAPSS."""

from __future__ import annotations

import numpy as np
import pandas as pd

from src.pipelines.schemas import INFORMATIVE_SENSORS, OP_SETTING_COLS


def add_rul_target(df: pd.DataFrame, rul_cap: int | None = 125) -> pd.DataFrame:
    """Construct RUL target on training trajectories only.

    RUL = (last observed cycle for that engine) - (current cycle).
    Optionally adds `rul_capped = min(RUL, rul_cap)`.
    """
    out = df.copy()
    max_cycles = out.groupby("unit_number")["cycle"].transform("max")
    out["rul"] = (max_cycles - out["cycle"]).astype(int)
    if rul_cap is not None:
        out["rul_capped"] = np.minimum(out["rul"], rul_cap).astype(int)
    return out


def drop_constant_sensors(df: pd.DataFrame, threshold: float = 1e-6) -> list[str]:
    """Identify sensor columns with variance below threshold (fit on train only)."""
    sensor_cols = [c for c in df.columns if c.startswith("sensor_")]
    return [c for c in sensor_cols if float(df[c].std(ddof=0)) <= threshold]


def build_features(
    df: pd.DataFrame,
    sensor_cols: list[str] | None = None,
    windows: tuple[int, ...] = (5, 10),
) -> pd.DataFrame:
    """Build leakage-free time-series features using current and past observations only."""
    if df.empty:
        return df.copy()

    sensors = sensor_cols if sensor_cols is not None else [c for c in INFORMATIVE_SENSORS if c in df.columns]
    out = df.sort_values(["unit_number", "cycle"]).reset_index(drop=True).copy()

    # Cycle progression without using future max_cycle (prevents leakage at inference)
    out["cycle_log"] = np.log1p(out["cycle"].astype(float))

    grouped = out.groupby("unit_number", sort=False)
    feature_frames: list[pd.DataFrame] = []

    for col in sensors:
        new_cols: dict[str, pd.Series] = {}
        new_cols[f"{col}_delta"] = grouped[col].diff().fillna(0.0)
        for w in windows:
            roll = grouped[col].rolling(window=w, min_periods=1)
            mean_s = roll.mean().reset_index(level=0, drop=True)
            std_s = roll.std(ddof=0).fillna(0.0).reset_index(level=0, drop=True)
            new_cols[f"{col}_roll_mean_{w}"] = mean_s
            new_cols[f"{col}_roll_std_{w}"] = std_s
            # Simple directional trend over the rolling window
            new_cols[f"{col}_trend_{w}"] = (out[col] - grouped[col].shift(w - 1).fillna(out[col])) / float(max(w - 1, 1))
        feature_frames.append(pd.DataFrame(new_cols, index=out.index))

    if feature_frames:
        out = pd.concat([out, *feature_frames], axis=1)
    return out


def get_feature_columns(df: pd.DataFrame) -> list[str]:
    """Return deterministic sorted list of model feature columns (excludes IDs & targets)."""
    exclude = {
        "event_id", "machine_id", "unit_number", "cycle",
        "rul", "rul_capped", "source_file", "pipeline_version",
        "processing_status", "ingestion_timestamp", "ingestion_date",
        "event_timestamp", "event_date", "schema_version",
    }
    allowed_prefixes = ("op_setting_", "sensor_", "cycle_log")
    return sorted(
        c for c in df.columns
        if c not in exclude and c.startswith(allowed_prefixes)
    )


def engine_level_split(
    df: pd.DataFrame,
    val_fraction: float = 0.2,
    random_seed: int = 42,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Split DataFrame by engine ID (unit_number) to prevent trajectory leakage."""
    engines = np.sort(df["unit_number"].unique())
    if len(engines) < 2:
        raise ValueError("Need at least 2 distinct engines for an engine-level split.")

    rng = np.random.default_rng(random_seed)
    shuffled = rng.permutation(engines)
    n_val = max(1, int(round(len(engines) * val_fraction)))
    n_val = min(n_val, len(engines) - 1)
    val_ids = set(shuffled[:n_val].tolist())

    val_df = df[df["unit_number"].isin(val_ids)].copy()
    train_df = df[~df["unit_number"].isin(val_ids)].copy()
    return train_df, val_df
