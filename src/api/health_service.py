"""Documented application rules for mapping predicted RUL to health status."""

from __future__ import annotations

from src.models.model_config import CRITICAL_RUL_MAX, WARNING_RUL_MAX


def classify_health_status(
    predicted_rul_cycles: float,
    critical_max: float = CRITICAL_RUL_MAX,
    warning_max: float = WARNING_RUL_MAX,
) -> str:
    """Classify machine health from predicted Remaining Useful Life (cycles).

    Application rules:
    - CRITICAL: predicted_rul_cycles <= 25.0
    - WARNING:  25.0 < predicted_rul_cycles <= 60.0
    - HEALTHY:  predicted_rul_cycles > 60.0
    """
    if predicted_rul_cycles <= critical_max:
        return "CRITICAL"
    if predicted_rul_cycles <= warning_max:
        return "WARNING"
    return "HEALTHY"
