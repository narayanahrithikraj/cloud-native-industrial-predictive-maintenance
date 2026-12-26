"""Prediction client supporting local model serving, mock testing, and Vertex AI.

Modes (set via PREDICTION_MODE env var):
- 'local':  Loads artifacts/model_v1/model.joblib + metadata.json (₹0, real predictions)
- 'mock':   Deterministic stub for unit tests (default if unset)
- 'vertex': Authenticated Vertex AI online prediction endpoint (cloud-ready)
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from src.models.predict import load_model_bundle, predict_rul


class VertexPredictionClient:
    def __init__(
        self,
        mode: str | None = None,
        project_id: str | None = None,
        region: str | None = None,
        endpoint_id: str | None = None,
        model_version: str | None = None,
        model_dir: str | None = None,
        timeout_seconds: float = 10.0,
    ) -> None:
        self.mode = mode or os.getenv("PREDICTION_MODE", "mock")
        self.project_id = project_id or os.getenv("GCP_PROJECT_ID", "")
        self.region = region or os.getenv("GCP_REGION", "us-central1")
        self.endpoint_id = endpoint_id or os.getenv("VERTEX_ENDPOINT_ID", "")
        self.model_dir = Path(model_dir or os.getenv("LOCAL_MODEL_DIR", "artifacts/model_v1"))
        self.model_version = model_version or os.getenv("VERTEX_MODEL_VERSION", "v1")
        self.timeout_seconds = timeout_seconds

        self._local_model: Any = None
        self._local_metadata: dict[str, Any] | None = None

        if self.mode == "local":
            self._load_local()

    def _load_local(self) -> None:
        if not (self.model_dir / "model.joblib").exists():
            raise FileNotFoundError(
                f"Model file not found at {self.model_dir / 'model.joblib'}. "
                "Run: python -m src.models.train --input data/raw/train_FD001.txt --output-dir artifacts/model_v1"
            )
        self._local_model, self._local_metadata = load_model_bundle(self.model_dir)
        self.model_version = str(self._local_metadata.get("model_version", self.model_version))

    def predict(self, features: dict[str, float]) -> float:
        if self.mode == "local":
            if self._local_model is None or self._local_metadata is None:
                self._load_local()
            return predict_rul(self._local_model, self._local_metadata, features)

        if self.mode == "mock":
            sensor_sum = sum(v for v in features.values() if isinstance(v, (int, float)))
            stub = max(5.0, min(125.0, 100.0 - (abs(sensor_sum) % 85.0)))
            return round(float(stub), 2)

        if not self.project_id or not self.endpoint_id:
            raise RuntimeError("VERTEX_ENDPOINT_ID and GCP_PROJECT_ID are required in vertex mode.")

        from google.cloud import aiplatform

        aiplatform.init(project=self.project_id, location=self.region)
        endpoint = aiplatform.Endpoint(self.endpoint_id)
        response = endpoint.predict(instances=[features], timeout=self.timeout_seconds)
        if not response.predictions:
            raise RuntimeError("Vertex AI endpoint returned empty predictions.")
        pred: Any = response.predictions[0]
        if isinstance(pred, dict):
            pred = pred.get("value", pred.get("prediction", 0.0))
        return round(max(0.0, float(pred)), 2)