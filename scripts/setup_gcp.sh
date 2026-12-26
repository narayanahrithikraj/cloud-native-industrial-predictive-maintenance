#!/usr/bin/env bash
set -euo pipefail

# Required environment variables
: "${GCP_PROJECT_ID:?Set GCP_PROJECT_ID before running this script}"
REGION="${GCP_REGION:-us-central1}"
BUCKET="${GCS_BUCKET:-${GCP_PROJECT_ID}-industrial-raw-data}"

echo "Configuring project: ${GCP_PROJECT_ID} (${REGION})"
gcloud config set project "${GCP_PROJECT_ID}"

echo "Enabling required APIs..."
gcloud services enable \
  storage.googleapis.com \
  bigquery.googleapis.com \
  pubsub.googleapis.com \
  dataflow.googleapis.com \
  aiplatform.googleapis.com \
  run.googleapis.com \
  cloudbuild.googleapis.com \
  artifactregistry.googleapis.com

echo "Creating Cloud Storage bucket: gs://${BUCKET}"
gsutil mb -l "${REGION}" "gs://${BUCKET}" || true

echo "Creating Pub/Sub topic, subscription, and DLQ..."
gcloud pubsub topics create machine-telemetry || true
gcloud pubsub topics create machine-telemetry-dlq || true
gcloud pubsub subscriptions create machine-telemetry-sub \
  --topic=machine-telemetry \
  --dead-letter-topic=machine-telemetry-dlq \
  --max-delivery-attempts=5 || true

echo "Creating BigQuery datasets..."
bq --location=US mk -d "${GCP_PROJECT_ID}:industrial_bronze" || true
bq --location=US mk -d "${GCP_PROJECT_ID}:industrial_silver" || true
bq --location=US mk -d "${GCP_PROJECT_ID}:industrial_gold" || true

echo "Done. Next: apply sql/create_tables.sql after replacing PROJECT_ID with ${GCP_PROJECT_ID}."
