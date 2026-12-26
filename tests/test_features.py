"""Unit tests for RUL target construction, rolling features, and engine-level splits."""

from pathlib import Path
from src.features.feature_engineering import (
    add_rul_target,
    build_features,
    drop_constant_sensors,
    engine_level_split,
    get_feature_columns,
)
from src.ingestion.batch_ingestion import ingest_cmapss_file

FIXTURE = Path("data/fixtures/sample_train_FD001.txt")


def test_rul_target_and_cap():
    df, _, _ = ingest_cmapss_file(FIXTURE)
    out = add_rul_target(df, rul_cap=30)
    eng1 = out[out["unit_number"] == 1]
    assert eng1["rul"].min() == 0
    assert eng1["rul"].max() == 39
    assert eng1["rul_capped"].max() == 30


def test_engine_level_split_no_overlap():
    df, _, _ = ingest_cmapss_file(FIXTURE)
    train_df, val_df = engine_level_split(df, val_fraction=0.2, random_seed=42)
    train_ids = set(train_df["unit_number"].unique())
    val_ids = set(val_df["unit_number"].unique())
    assert len(train_ids & val_ids) == 0
    assert len(train_ids) + len(val_ids) == 5


def test_constant_sensor_detection_and_features():
    df, _, _ = ingest_cmapss_file(FIXTURE)
    const_sensors = drop_constant_sensors(df)
    assert "sensor_1" in const_sensors
    assert "sensor_5" in const_sensors
    feat_df = build_features(df, windows=(5,))
    cols = get_feature_columns(feat_df)
    assert "sensor_2_roll_mean_5" in cols
    assert "rul" not in cols
    assert "rul_capped" not in cols
