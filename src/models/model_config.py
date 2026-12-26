"""Centralized ML training configuration and health thresholds."""

from __future__ import annotations

MODEL_VERSION = "v1"
RANDOM_SEED = 42
RUL_CAP = 125
VAL_ENGINE_FRACTION = 0.2

CRITICAL_RUL_MAX = 25.0
WARNING_RUL_MAX = 60.0

XGBOOST_PARAMS = {
    "n_estimators": 200,
    "max_depth": 5,
    "learning_rate": 0.05,
    "subsample": 0.8,
    "colsample_bytree": 0.8,
    "random_state": RANDOM_SEED,
    "objective": "reg:squarederror",
    "n_jobs": -1,
}

RANDOM_FOREST_PARAMS = {
    "n_estimators": 100,
    "max_depth": 10,
    "random_state": RANDOM_SEED,
    "n_jobs": -1,
}
