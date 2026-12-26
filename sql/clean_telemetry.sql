-- Deterministic Bronze -> Silver cleaning and deduplication by event_id.
CREATE OR REPLACE TABLE `PROJECT_ID.industrial_silver.clean_engine_telemetry`
PARTITION BY ingestion_date
CLUSTER BY machine_id AS
SELECT
  event_id,
  machine_id,
  unit_number,
  cycle,
  op_setting_1,
  op_setting_2,
  op_setting_3,
  sensor_2, sensor_3, sensor_4,
  sensor_7, sensor_8, sensor_9,
  sensor_11, sensor_12, sensor_13,
  sensor_14, sensor_15, sensor_17,
  sensor_20, sensor_21,
  source_file,
  pipeline_version,
  ingestion_timestamp,
  ingestion_date
FROM (
  SELECT
    *,
    ROW_NUMBER() OVER (
      PARTITION BY event_id
      ORDER BY ingestion_timestamp DESC
    ) AS rn
  FROM `PROJECT_ID.industrial_bronze.raw_engine_telemetry`
  WHERE event_id IS NOT NULL
    AND machine_id IS NOT NULL
    AND cycle > 0
)
WHERE rn = 1;
