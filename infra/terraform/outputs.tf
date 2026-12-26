output "bucket_url" {
  value = "gs://${google_storage_bucket.raw_data.name}"
}

output "pubsub_topic_id" {
  value = google_pubsub_topic.telemetry.id
}
