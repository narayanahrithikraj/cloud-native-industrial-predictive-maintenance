terraform {
  required_version = ">= 1.5.0"
  required_providers {
    google = {
      source  = "hashicorp/google"
      version = "~> 5.0"
    }
  }
}

provider "google" {
  project = var.project_id
  region  = var.region
}

resource "google_storage_bucket" "raw_data" {
  name                        = var.bucket_name
  location                    = var.region
  uniform_bucket_level_access = true
  force_destroy               = false
}

resource "google_bigquery_dataset" "bronze" {
  dataset_id = "industrial_bronze"
  location   = "US"
}

resource "google_bigquery_dataset" "silver" {
  dataset_id = "industrial_silver"
  location   = "US"
}

resource "google_bigquery_dataset" "gold" {
  dataset_id = "industrial_gold"
  location   = "US"
}

resource "google_pubsub_topic" "telemetry" {
  name = "machine-telemetry"
}

resource "google_pubsub_topic" "telemetry_dlq" {
  name = "machine-telemetry-dlq"
}

resource "google_pubsub_subscription" "telemetry_sub" {
  name  = "machine-telemetry-sub"
  topic = google_pubsub_topic.telemetry.id

  dead_letter_policy {
    dead_letter_topic     = google_pubsub_topic.telemetry_dlq.id
    max_delivery_attempts = 5
  }
}
