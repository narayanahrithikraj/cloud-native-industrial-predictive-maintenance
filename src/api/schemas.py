"""Pydantic request and response schemas for the FastAPI serving layer."""

from __future__ import annotations

from typing import Literal
from pydantic import BaseModel, Field, field_validator


class PredictionRequest(BaseModel):
    machine_id: str = Field(..., min_length=1, max_length=64, examples=["engine_001"])
    cycle: int = Field(..., ge=1, le=10000, examples=[120])
    features: dict[str, float] = Field(
        ...,
        description="Numeric sensor and engineered feature values (no RUL label allowed).",
        examples=[{"op_setting_1": 0.002, "sensor_2": 642.5, "sensor_3": 1589.2}],
    )

    @field_validator("features")
    @classmethod
    def validate_features(cls, value: dict[str, float]) -> dict[str, float]:
        if not value:
            raise ValueError("features dictionary must not be empty")
        for forbidden in ("rul", "RUL", "rul_capped"):
            if forbidden in value:
                raise ValueError(f"forbidden target label '{forbidden}' in prediction request")
        return value


class PredictionResponse(BaseModel):
    machine_id: str
    cycle: int
    predicted_rul_cycles: float
    health_status: Literal["HEALTHY", "WARNING", "CRITICAL"]
    model_version: str
    prediction_timestamp: str
    correlation_id: str


class HealthResponse(BaseModel):
    status: str
    prediction_mode: str
    bigquery_mode: str
    model_version: str


class MachineSummary(BaseModel):
    machine_id: str
    latest_cycle: int
    latest_predicted_rul: float
    health_status: Literal["HEALTHY", "WARNING", "CRITICAL"]
    last_updated_timestamp: str


class AlertRecord(BaseModel):
    alert_id: str
    machine_id: str
    health_status: Literal["WARNING", "CRITICAL"]
    predicted_rul_cycles: float
    message: str
    created_timestamp: str
