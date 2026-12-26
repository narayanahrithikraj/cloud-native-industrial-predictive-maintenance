"""Reproducible RUL model training script (local or Vertex AI custom training).

Trains a baseline Random Forest regressor and an XGBoost regressor using an
engine-level train/validation split to prevent trajectory leakage. Saves the
selected model artifact, feature schema, preprocessing metadata, and evaluation report.
"""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
import numpy as np

from src.features.feature_engineering import (
    add_rul_target,
    build_features,
    drop_constant_sensors,
    engine_level_split,
    get_feature_columns,
)
from src.ingestion.batch_ingestion import ingest_cmapss_file
from src.models.evaluate import compute_regression_metrics, save_evaluation_report
from src.models.model_config import (
    MODEL_VERSION,
    RANDOM_FOREST_PARAMS,
    RANDOM_SEED,
    RUL_CAP,
    VAL_ENGINE_FRACTION,
    XGBOOST_PARAMS,
)


def train_and_evaluate(
    input_file: Path,
    output_dir: Path,
    use_capped_rul: bool = True,
    rul_cap: int = RUL_CAP,
    val_fraction: float = VAL_ENGINE_FRACTION,
    random_seed: int = RANDOM_SEED,
    model_version: str = MODEL_VERSION,
) -> dict[str, Any]:
    import joblib
    from sklearn.ensemble import RandomForestRegressor
    from xgboost import XGBRegressor

    output_dir.mkdir(parents=True, exist_ok=True)
    df_valid, df_err, _ = ingest_cmapss_file(input_file)
    if df_valid.empty:
        raise ValueError(f"No valid rows ingested from {input_file}")

    df_labeled = add_rul_target(df_valid, rul_cap=rul_cap)
    train_raw, val_raw = engine_level_split(
        df_labeled,
        val_fraction=val_fraction,
        random_seed=random_seed,
    )

    # Fit constant-sensor removal strictly on the training partition
    const_sensors = drop_constant_sensors(train_raw)
    kept_sensors = [
        c for c in train_raw.columns
        if c.startswith("sensor_") and c not in const_sensors
    ]

    train_feat = build_features(train_raw, sensor_cols=kept_sensors)
    val_feat = build_features(val_raw, sensor_cols=kept_sensors)

    target_col = "rul_capped" if use_capped_rul else "rul"
    feature_cols = get_feature_columns(train_feat)

    X_train = train_feat[feature_cols].fillna(0.0).to_numpy(dtype=float)
    y_train = train_feat[target_col].to_numpy(dtype=float)
    X_val = val_feat[feature_cols].fillna(0.0).to_numpy(dtype=float)
    y_val = val_feat[target_col].to_numpy(dtype=float)

    # 1. Baseline model: Random Forest Regressor
    rf = RandomForestRegressor(**RANDOM_FOREST_PARAMS)
    rf.fit(X_train, y_train)
    rf_preds = np.clip(rf.predict(X_val), 0.0, None)
    rf_metrics = compute_regression_metrics(y_val, rf_preds)

    # 2. Main model: XGBoost Regressor
    xgb = XGBRegressor(**XGBOOST_PARAMS)
    xgb.fit(X_train, y_train, eval_set=[(X_val, y_val)], verbose=False)
    xgb_preds = np.clip(xgb.predict(X_val), 0.0, None)
    xgb_metrics = compute_regression_metrics(y_val, xgb_preds)

    # Select best model by lowest validation RMSE
    if xgb_metrics["rmse"] <= rf_metrics["rmse"]:
        selected_name = "xgboost"
        selected_model = xgb
        selected_metrics = xgb_metrics
    else:
        selected_name = "random_forest"
        selected_model = rf
        selected_metrics = rf_metrics

    model_path = output_dir / "model.joblib"
    joblib.dump(selected_model, model_path)

    metadata = {
        "model_version": model_version,
        "selected_model": selected_name,
        "trained_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "source_file": input_file.name,
        "invalid_rows_quarantined": int(len(df_err)),
        "target_definition": target_col,
        "rul_cap": rul_cap if use_capped_rul else None,
        "split_strategy": "engine_level_split",
        "val_engine_fraction": val_fraction,
        "random_seed": random_seed,
        "train_engines": int(train_raw["unit_number"].nunique()),
        "val_engines": int(val_raw["unit_number"].nunique()),
        "train_rows": int(len(train_feat)),
        "val_rows": int(len(val_feat)),
        "dropped_constant_sensors": const_sensors,
        "kept_sensors": kept_sensors,
        "feature_columns": feature_cols,
        "metrics": {
            "baseline_random_forest": rf_metrics,
            "xgboost": xgb_metrics,
            "selected": selected_metrics,
        },
        "hyperparameters": {
            "random_forest": RANDOM_FOREST_PARAMS,
            "xgboost": XGBOOST_PARAMS,
        },
    }

    (output_dir / "metadata.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    save_evaluation_report(metadata["metrics"], output_dir / "evaluation_report.json")
    return metadata


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Train RUL baseline and XGBoost models.")
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, default=Path("artifacts/model_v1"))
    parser.add_argument("--uncapped", action="store_true", help="Use uncapped RUL target.")
    args = parser.parse_args()
    meta = train_and_evaluate(args.input, args.output_dir, use_capped_rul=not args.uncapped)
    print(f"Selected model: {meta['selected_model']} | Val metrics: {meta['metrics']['selected']}")
