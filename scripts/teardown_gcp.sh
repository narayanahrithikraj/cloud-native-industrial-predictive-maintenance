#!/usr/bin/env bash
set -euo pipefail

: "${GCP_PROJECT_ID:?Set GCP_PROJECT_ID before running teardown}"
REGION="${GCP_REGION:-us-central1}"

echo "Deleting Cloud Run service (if exists)..."
gcloud run services delete industrial-ai-api --region="${REGION}" --quiet || true

echo "Deleting Pub/Sub subscription and topics..."
gcloud pubsub subscriptions delete machine-telemetry-sub --quiet || true
gcloud pubsub topics delete machine-telemetry --quiet || true
gcloud pubsub topics delete machine-telemetry-dlq --quiet || true

echo "Reminder: Undeploy and delete any active Vertex AI endpoints in the Console or via gcloud ai endpoints."
echo "Reminder: Delete staging/temp files in gs://${GCS_BUCKET:-<bucket>}/dataflow/ and remove unused BigQuery datasets when done."
