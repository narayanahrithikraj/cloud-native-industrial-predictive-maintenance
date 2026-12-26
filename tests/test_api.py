"""Unit tests for FastAPI endpoints using TestClient (mock Vertex & BigQuery mode)."""

from fastapi.testclient import TestClient
from src.api.main import app

client = TestClient(app)


def test_health():
    resp = client.get("/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert "model_version" in body


def test_predict_and_history():
    payload = {
        "machine_id": "engine_001",
        "cycle": 120,
        "features": {"op_setting_1": 0.002, "sensor_2": 642.5, "sensor_3": 1589.2},
    }
    resp = client.post("/predict", json=payload)
    assert resp.status_code == 200
    body = resp.json()
    assert body["machine_id"] == "engine_001"
    assert body["health_status"] in ("HEALTHY", "WARNING", "CRITICAL")
    assert "correlation_id" in body

    hist = client.get("/machines/engine_001/history")
    assert hist.status_code == 200
    assert len(hist.json()) >= 1


def test_predict_rejects_rul_label():
    payload = {
        "machine_id": "engine_001",
        "cycle": 120,
        "features": {"sensor_2": 642.5, "rul": 30.0},
    }
    resp = client.post("/predict", json=payload)
    assert resp.status_code == 422


def test_machines_and_404():
    assert client.get("/machines").status_code == 200
    assert client.get("/machines/nonexistent_engine").status_code == 404
    assert client.get("/alerts").status_code == 200
    assert client.get("/metrics").status_code == 200
