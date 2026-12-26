"""BigQuery client for machine queries and prediction history persistence.

Supports `BIGQUERY_MODE=mock` with in-memory storage for local development and tests.
"""

from __future__ import annotations

import os
import uuid
from datetime import datetime, timezone
from typing import Any


class BigQueryRepository:
    def __init__(
        self,
        mode: str | None = None,
        project_id: str | None = None,
        gold_dataset: str | None = None,
    ) -> None:
        self.mode = mode or os.getenv("BIGQUERY_MODE", "mock")
        self.project_id = project_id or os.getenv("GCP_PROJECT_ID", "")
        self.gold_dataset = gold_dataset or os.getenv("BQ_GOLD_DATASET", "industrial_gold")

        # In-memory store used only in mock mode
        self._predictions: list[dict[str, Any]] = []
        self._alerts: list[dict[str, Any]] = []
        self._machines: dict[str, dict[str, Any]] = {
            "engine_001": {
                "machine_id": "engine_001",
                "latest_cycle": 120,
                "latest_predicted_rul": 42.5,
                "health_status": "WARNING",
                "last_updated_timestamp": "2026-12-26T10:30:00Z",
            },
            "engine_002": {
                "machine_id": "engine_002",
                "latest_cycle": 95,
                "latest_predicted_rul": 88.0,
                "health_status": "HEALTHY",
                "last_updated_timestamp": "2026-12-26T10:30:00Z",
            },
        }

    def save_prediction(
        self,
        machine_id: str,
        cycle: int,
        predicted_rul: float,
        health_status: str,
        model_version: str,
        prediction_timestamp: str,
    ) -> None:
        row = {
            "prediction_id": str(uuid.uuid4()),
            "machine_id": machine_id,
            "cycle": cycle,
            "predicted_rul_cycles": predicted_rul,
            "health_status": health_status,
            "model_version": model_version,
            "prediction_timestamp": prediction_timestamp,
            "prediction_date": prediction_timestamp[:10],
        }
        if self.mode == "mock":
            self._predictions.append(row)
            self._machines[machine_id] = {
                "machine_id": machine_id,
                "latest_cycle": cycle,
                "latest_predicted_rul": predicted_rul,
                "health_status": health_status,
                "last_updated_timestamp": prediction_timestamp,
            }
            if health_status in ("WARNING", "CRITICAL"):
                self._alerts.append({
                    "alert_id": str(uuid.uuid4()),
                    "machine_id": machine_id,
                    "health_status": health_status,
                    "predicted_rul_cycles": predicted_rul,
                    "message": f"Machine {machine_id} is {health_status} (RUL={predicted_rul} cycles).",
                    "created_timestamp": prediction_timestamp,
                })
            return

        from google.cloud import bigquery

        client = bigquery.Client(project=self.project_id)
        table_id = f"{self.project_id}.{self.gold_dataset}.rul_predictions"
        errors = client.insert_rows_json(table_id, [row])
        if errors:
            raise RuntimeError(f"Failed to insert prediction into BigQuery: {errors}")

    def list_machines(self) -> list[str]:
        if self.mode == "mock":
            return sorted(self._machines.keys())

        from google.cloud import bigquery

        client = bigquery.Client(project=self.project_id)
        query = f"""
            SELECT DISTINCT machine_id
            FROM `{self.project_id}.{self.gold_dataset}.machine_health_summary`
            ORDER BY machine_id
        """
        return [r.machine_id for r in client.query(query).result()]

    def get_machine_summary(self, machine_id: str) -> dict[str, Any] | None:
        if self.mode == "mock":
            return self._machines.get(machine_id)

        from google.cloud import bigquery

        client = bigquery.Client(project=self.project_id)
        query = f"""
            SELECT machine_id, latest_cycle, latest_predicted_rul, health_status,
                   CAST(last_updated_timestamp AS STRING) AS last_updated_timestamp
            FROM `{self.project_id}.{self.gold_dataset}.machine_health_summary`
            WHERE machine_id = @machine_id
            LIMIT 1
        """
        job_config = bigquery.QueryJobConfig(
            query_parameters=[bigquery.ScalarQueryParameter("machine_id", "STRING", machine_id)]
        )
        rows = list(client.query(query, job_config=job_config).result())
        return dict(rows[0]) if rows else None

    def get_machine_history(self, machine_id: str, limit: int = 100) -> list[dict[str, Any]]:
        if self.mode == "mock":
            return [p for p in self._predictions if p["machine_id"] == machine_id][-limit:]

        from google.cloud import bigquery

        client = bigquery.Client(project=self.project_id)
        query = f"""
            SELECT machine_id, cycle, predicted_rul_cycles, health_status, model_version,
                   CAST(prediction_timestamp AS STRING) AS prediction_timestamp
            FROM `{self.project_id}.{self.gold_dataset}.rul_predictions`
            WHERE machine_id = @machine_id
            ORDER BY prediction_timestamp DESC
            LIMIT @limit
        """
        job_config = bigquery.QueryJobConfig(
            query_parameters=[
                bigquery.ScalarQueryParameter("machine_id", "STRING", machine_id),
                bigquery.ScalarQueryParameter("limit", "INT64", limit),
            ]
        )
        return [dict(r) for r in client.query(query, job_config=job_config).result()]

    def get_alerts(self, limit: int = 50) -> list[dict[str, Any]]:
        if self.mode == "mock":
            return self._alerts[-limit:]

        from google.cloud import bigquery

        client = bigquery.Client(project=self.project_id)
        query = f"""
            SELECT alert_id, machine_id, health_status, predicted_rul_cycles, message,
                   CAST(created_timestamp AS STRING) AS created_timestamp
            FROM `{self.project_id}.{self.gold_dataset}.maintenance_alerts`
            ORDER BY created_timestamp DESC
            LIMIT @limit
        """
        job_config = bigquery.QueryJobConfig(
            query_parameters=[bigquery.ScalarQueryParameter("limit", "INT64", limit)]
        )
        return [dict(r) for r in client.query(query, job_config=job_config).result()]

    def get_metrics(self) -> dict[str, Any]:
        if self.mode == "mock":
            return {
                "total_monitored_engines": len(self._machines),
                "total_predictions_logged": len(self._predictions),
                "active_alerts": len(self._alerts),
                "timestamp": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
            }

        from google.cloud import bigquery

        client = bigquery.Client(project=self.project_id)
        query = f"""
            SELECT
              COUNT(DISTINCT machine_id) AS total_monitored_engines,
              COUNTIF(health_status = 'WARNING') AS warning_engines,
              COUNTIF(health_status = 'CRITICAL') AS critical_engines,
              ROUND(AVG(latest_predicted_rul), 2) AS avg_predicted_rul
            FROM `{self.project_id}.{self.gold_dataset}.machine_health_summary`
        """
        rows = list(client.query(query).result())
        return dict(rows[0]) if rows else {}
