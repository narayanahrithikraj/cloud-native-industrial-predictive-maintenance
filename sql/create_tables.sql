-- Replace PROJECT_ID with your actual GCP project ID before running.
-- Creates Bronze, Silver, and Gold datasets and tables.

CREATE SCHEMA IF NOT EXISTS `PROJECT_ID.industrial_bronze` OPTIONS(location = 'US');
CREATE SCHEMA IF NOT EXISTS `PROJECT_ID.industrial_silver` OPTIONS(location = 'US');
CREATE SCHEMA IF NOT EXISTS `PROJECT_ID.industrial_gold` OPTIONS(location = 'US');

-- BRONZE LAYER
CREATE TABLE IF NOT EXISTS `PROJECT_ID.industrial_bronze.raw_engine_telemetry` (
  event_id STRING,
  machine_id STRING,
  unit_number INT64,
  cycle INT64,
  op_setting_1 FLOAT64,
  op_setting_2 FLOAT64,
  op_setting_3 FLOAT64,
  sensor_1 FLOAT64, sensor_2 FLOAT64, sensor_3 FLOAT64,
  sensor_4 FLOAT64, sensor_5 FLOAT64, sensor_6 FLOAT64,
  sensor_7 FLOAT64, sensor_8 FLOAT64, sensor_9 FLOAT64,
  sensor_10 FLOAT64, sensor_11 FLOAT64, sensor_12 FLOAT64,
  sensor_13 FLOAT64, sensor_14 FLOAT64, sensor_15 FLOAT64,
  sensor_16 FLOAT64, sensor_17 FLOAT64, sensor_18 FLOAT64,
  sensor_19 FLOAT64, sensor_20 FLOAT64, sensor_21 FLOAT64,
  source_file STRING,
  pipeline_version STRING,
  processing_status STRING,
  ingestion_timestamp TIMESTAMP,
  ingestion_date DATE
)
PARTITION BY ingestion_date
CLUSTER BY machine_id;

CREATE TABLE IF NOT EXISTS `PROJECT_ID.industrial_bronze.raw_stream_events` (
  event_id STRING,
  event_timestamp TIMESTAMP,
  machine_id STRING,
  cycle INT64,
  payload_json STRING,
  schema_version STRING,
  ingestion_timestamp TIMESTAMP,
  ingestion_date DATE
)
PARTITION BY ingestion_date
CLUSTER BY machine_id;

-- SILVER LAYER
CREATE TABLE IF NOT EXISTS `PROJECT_ID.industrial_silver.clean_engine_telemetry` (
  event_id STRING NOT NULL,
  machine_id STRING NOT NULL,
  unit_number INT64 NOT NULL,
  cycle INT64 NOT NULL,
  op_setting_1 FLOAT64,
  op_setting_2 FLOAT64,
  op_setting_3 FLOAT64,
  sensor_2 FLOAT64, sensor_3 FLOAT64, sensor_4 FLOAT64,
  sensor_7 FLOAT64, sensor_8 FLOAT64, sensor_9 FLOAT64,
  sensor_11 FLOAT64, sensor_12 FLOAT64, sensor_13 FLOAT64,
  sensor_14 FLOAT64, sensor_15 FLOAT64, sensor_17 FLOAT64,
  sensor_20 FLOAT64, sensor_21 FLOAT64,
  source_file STRING,
  pipeline_version STRING,
  ingestion_timestamp TIMESTAMP,
  ingestion_date DATE
)
PARTITION BY ingestion_date
CLUSTER BY machine_id;

CREATE TABLE IF NOT EXISTS `PROJECT_ID.industrial_silver.validated_sensor_events` (
  event_id STRING NOT NULL,
  event_timestamp TIMESTAMP NOT NULL,
  machine_id STRING NOT NULL,
  cycle INT64 NOT NULL,
  op_setting_1 FLOAT64,
  op_setting_2 FLOAT64,
  op_setting_3 FLOAT64,
  sensor_2 FLOAT64, sensor_3 FLOAT64, sensor_4 FLOAT64,
  sensor_7 FLOAT64, sensor_8 FLOAT64, sensor_9 FLOAT64,
  sensor_11 FLOAT64, sensor_12 FLOAT64, sensor_13 FLOAT64,
  sensor_14 FLOAT64, sensor_15 FLOAT64, sensor_17 FLOAT64,
  sensor_20 FLOAT64, sensor_21 FLOAT64,
  schema_version STRING,
  ingestion_timestamp TIMESTAMP,
  event_date DATE
)
PARTITION BY event_date
CLUSTER BY machine_id;

CREATE TABLE IF NOT EXISTS `PROJECT_ID.industrial_silver.data_quality_errors` (
  error_id STRING,
  source_type STRING,
  event_id STRING,
  machine_id STRING,
  error_reason STRING,
  raw_record STRING,
  pipeline_version STRING,
  ingestion_timestamp TIMESTAMP,
  ingestion_date DATE
)
PARTITION BY ingestion_date;

-- GOLD LAYER
CREATE TABLE IF NOT EXISTS `PROJECT_ID.industrial_gold.machine_features` (
  event_id STRING,
  machine_id STRING,
  cycle INT64,
  rul INT64,
  rul_capped INT64,
  cycle_norm FLOAT64,
  op_setting_1 FLOAT64,
  op_setting_2 FLOAT64,
  op_setting_3 FLOAT64,
  sensor_2 FLOAT64,
  sensor_2_roll_mean_5 FLOAT64,
  sensor_2_roll_std_5 FLOAT64,
  sensor_2_delta FLOAT64,
  sensor_3 FLOAT64,
  sensor_3_roll_mean_5 FLOAT64,
  sensor_4 FLOAT64,
  sensor_4_roll_mean_5 FLOAT64,
  sensor_7 FLOAT64,
  sensor_7_roll_mean_5 FLOAT64,
  sensor_11 FLOAT64,
  sensor_11_roll_mean_5 FLOAT64,
  sensor_12 FLOAT64,
  sensor_12_roll_mean_5 FLOAT64,
  ingestion_date DATE
)
PARTITION BY ingestion_date
CLUSTER BY machine_id;

CREATE TABLE IF NOT EXISTS `PROJECT_ID.industrial_gold.rul_predictions` (
  prediction_id STRING,
  machine_id STRING,
  cycle INT64,
  predicted_rul_cycles FLOAT64,
  health_status STRING,
  model_version STRING,
  prediction_timestamp TIMESTAMP,
  prediction_date DATE
)
PARTITION BY prediction_date
CLUSTER BY machine_id;

CREATE TABLE IF NOT EXISTS `PROJECT_ID.industrial_gold.machine_health_summary` (
  machine_id STRING,
  latest_cycle INT64,
  latest_predicted_rul FLOAT64,
  health_status STRING,
  last_updated_timestamp TIMESTAMP
);

CREATE TABLE IF NOT EXISTS `PROJECT_ID.industrial_gold.maintenance_alerts` (
  alert_id STRING,
  machine_id STRING,
  health_status STRING,
  predicted_rul_cycles FLOAT64,
  message STRING,
  created_timestamp TIMESTAMP,
  alert_date DATE
)
PARTITION BY alert_date
CLUSTER BY machine_id;

CREATE TABLE IF NOT EXISTS `PROJECT_ID.industrial_gold.pipeline_metrics` (
  run_id STRING,
  pipeline_name STRING,
  pipeline_version STRING,
  rows_received INT64,
  rows_processed INT64,
  rows_invalid INT64,
  rows_duplicate INT64,
  duration_seconds FLOAT64,
  status STRING,
  recorded_timestamp TIMESTAMP,
  recorded_date DATE
)
PARTITION BY recorded_date;
