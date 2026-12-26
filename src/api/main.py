"""FastAPI serving layer for the Cloud-Native Industrial Data & Predictive Maintenance Platform."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.responses import FileResponse

from src.api.bigquery_client import BigQueryRepository
from src.api.health_service import classify_health_status
from src.api.logging_config import get_logger
from src.api.schemas import (
    AlertRecord,
    HealthResponse,
    MachineSummary,
    PredictionRequest,
    PredictionResponse,
)
from src.api.vertex_client import VertexPredictionClient

logger = get_logger()

app = FastAPI(
    title="Industrial Predictive Maintenance API",
    version="1.0.0",
    description="Validates telemetry requests, serves RUL predictions via Vertex AI, and persists history in BigQuery.",
)

vertex_client = VertexPredictionClient()
bq_repo = BigQueryRepository()

DASHBOARD_PATH = Path(__file__).parent / "static" / "dashboard.html"


@app.middleware("http")
async def add_correlation_id(request: Request, call_next):
    corr_id = request.headers.get("X-Correlation-ID", str(uuid.uuid4()))
    request.state.correlation_id = corr_id
    response = await call_next(request)
    response.headers["X-Correlation-ID"] = corr_id
    return response


@app.get("/", include_in_schema=False)
def dashboard():
    if not DASHBOARD_PATH.exists():
        raise HTTPException(
            status_code=404,
            detail=f"Dashboard file not found at {DASHBOARD_PATH}. Place dashboard.html there.",
        )
    return FileResponse(DASHBOARD_PATH)


@app.get("/health", response_model=HealthResponse)
def health_check() -> HealthResponse:
    return HealthResponse(
        status="ok",
        prediction_mode=vertex_client.mode,
        bigquery_mode=bq_repo.mode,
        model_version=vertex_client.model_version,
    )


@app.post("/predict", response_model=PredictionResponse)
def predict(payload: PredictionRequest, request: Request) -> PredictionResponse:
    corr_id = getattr(request.state, "correlation_id", str(uuid.uuid4()))
    now_iso = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")

    try:
        predicted_rul = vertex_client.predict(payload.features)
    except Exception as exc:
        logger.error(
            "Upstream prediction failure",
            extra={
                "correlation_id": corr_id,
                "event_data": {"machine_id": payload.machine_id, "error": str(exc)},
            },
        )
        raise HTTPException(status_code=502, detail="Prediction service unavailable.") from exc

    health_status = classify_health_status(predicted_rul)

    try:
        bq_repo.save_prediction(
            machine_id=payload.machine_id,
            cycle=payload.cycle,
            predicted_rul=predicted_rul,
            health_status=health_status,
            model_version=vertex_client.model_version,
            prediction_timestamp=now_iso,
        )
    except Exception as exc:
        logger.warning(
            "Failed to persist prediction history",
            extra={
                "correlation_id": corr_id,
                "event_data": {"machine_id": payload.machine_id, "error": str(exc)},
            },
        )

    logger.info(
        "Prediction served",
        extra={
            "correlation_id": corr_id,
            "event_data": {
                "machine_id": payload.machine_id,
                "cycle": payload.cycle,
                "predicted_rul_cycles": predicted_rul,
                "health_status": health_status,
            },
        },
    )

    return PredictionResponse(
        machine_id=payload.machine_id,
        cycle=payload.cycle,
        predicted_rul_cycles=predicted_rul,
        health_status=health_status,
        model_version=vertex_client.model_version,
        prediction_timestamp=now_iso,
        correlation_id=corr_id,
    )


@app.get("/machines", response_model=list[str])
def list_machines() -> list[str]:
    return bq_repo.list_machines()


@app.get("/machines/{machine_id}", response_model=MachineSummary)
def get_machine(machine_id: str) -> MachineSummary:
    summary = bq_repo.get_machine_summary(machine_id)
    if summary is None:
        raise HTTPException(status_code=404, detail=f"Machine '{machine_id}' not found.")
    return MachineSummary(**summary)


@app.get("/machines/{machine_id}/history")
def get_machine_history(machine_id: str, limit: int = Query(default=100, ge=1, le=1000)):
    return bq_repo.get_machine_history(machine_id, limit=limit)


@app.get("/alerts", response_model=list[AlertRecord])
def get_alerts(limit: int = Query(default=50, ge=1, le=500)) -> list[AlertRecord]:
    return [AlertRecord(**a) for a in bq_repo.get_alerts(limit=limit)]


@app.get("/metrics")
def get_metrics():
    return bq_repo.get_metrics()