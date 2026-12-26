"""Local batch/single prediction helper loading a packaged model artifact."""

from __future__ import annotations

import json
from pathlib import Path
import numpy as np


def load_model_bundle(model_dir: Path):
    import joblib

    model = joblib.load(model_dir / "model.joblib")
    metadata = json.loads((model_dir / "metadata.json").read_text(encoding="utf-8"))
    return model, metadata


def predict_rul(model, metadata: dict, feature_dict: dict[str, float]) -> float:
    feature_cols = metadata["feature_columns"]
    row = np.array([[float(feature_dict.get(col, 0.0)) for col in feature_cols]], dtype=float)
    pred = float(model.predict(row)[0])
    return round(max(0.0, pred), 2)
