"""Regression evaluation metrics for RUL estimation.

Never reports an 'accuracy percentage' for a regression problem.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any
import numpy as np


def nasa_asymmetric_score(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    """NASA C-MAPSS asymmetric scoring function (penalizes late predictions more heavily)."""
    diff = np.asarray(y_pred, dtype=float) - np.asarray(y_true, dtype=float)
    score = np.where(diff < 0, np.exp(-diff / 13.0) - 1.0, np.exp(diff / 10.0) - 1.0)
    return float(np.sum(score))


def compute_regression_metrics(y_true: np.ndarray, y_pred: np.ndarray) -> dict[str, float]:
    """Compute MAE, RMSE, R-squared, and NASA asymmetric score."""
    yt = np.asarray(y_true, dtype=float)
    yp = np.asarray(y_pred, dtype=float)
    err = yp - yt
    mae = float(np.mean(np.abs(err)))
    rmse = float(math.sqrt(np.mean(err ** 2)))
    ss_res = float(np.sum(err ** 2))
    ss_tot = float(np.sum((yt - np.mean(yt)) ** 2))
    r2 = float(1.0 - ss_res / ss_tot) if ss_tot > 0 else 0.0
    nasa = nasa_asymmetric_score(yt, yp)
    return {
        "mae": round(mae, 4),
        "rmse": round(rmse, 4),
        "r_squared": round(r2, 4),
        "nasa_score": round(nasa, 2),
        "n_samples": int(len(yt)),
    }


def save_evaluation_report(report: dict[str, Any], output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
