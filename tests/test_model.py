"""Unit tests for regression evaluation metrics."""

import numpy as np
from src.models.evaluate import compute_regression_metrics, nasa_asymmetric_score


def test_regression_metrics_perfect():
    y = np.array([10.0, 20.0, 30.0])
    m = compute_regression_metrics(y, y)
    assert m["mae"] == 0.0
    assert m["rmse"] == 0.0
    assert m["r_squared"] == 1.0
    assert m["nasa_score"] == 0.0


def test_nasa_score_penalizes_late_more_than_early():
    y_true = np.array([50.0])
    early = nasa_asymmetric_score(y_true, np.array([40.0]))
    late = nasa_asymmetric_score(y_true, np.array([60.0]))
    assert late > early
