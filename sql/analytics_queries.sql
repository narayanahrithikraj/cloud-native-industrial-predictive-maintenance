-- Fleet Overview KPIs
SELECT
  COUNT(DISTINCT machine_id) AS total_monitored_engines,
  COUNTIF(health_status = 'WARNING') AS warning_engines,
  COUNTIF(health_status = 'CRITICAL') AS critical_engines,
  ROUND(AVG(latest_predicted_rul), 2) AS avg_predicted_rul
FROM `PROJECT_ID.industrial_gold.machine_health_summary`;

-- Risk distribution by health status
SELECT
  health_status,
  COUNT(*) AS engine_count
FROM `PROJECT_ID.industrial_gold.machine_health_summary`
GROUP BY health_status
ORDER BY engine_count DESC;

-- Machine detail sensor trend (replace 'engine_001' with selected engine)
SELECT
  cycle,
  sensor_2,
  sensor_3,
  sensor_4,
  sensor_7,
  sensor_11,
  rul
FROM `PROJECT_ID.industrial_gold.machine_features`
WHERE machine_id = 'engine_001'
  AND ingestion_date >= DATE_SUB(CURRENT_DATE(), INTERVAL 30 DAY)
ORDER BY cycle ASC;

-- Pipeline data quality summary
SELECT
  recorded_date,
  pipeline_name,
  SUM(rows_received) AS total_received,
  SUM(rows_processed) AS total_processed,
  SUM(rows_invalid) AS total_invalid,
  SUM(rows_duplicate) AS total_duplicate,
  ROUND(AVG(duration_seconds), 2) AS avg_duration_sec
FROM `PROJECT_ID.industrial_gold.pipeline_metrics`
GROUP BY recorded_date, pipeline_name
ORDER BY recorded_date DESC;

-- Benchmark query (run with and without partition filter / clustering to compare bytes processed)
SELECT
  machine_id,
  cycle,
  sensor_2_roll_mean_5,
  sensor_11_roll_mean_5
FROM `PROJECT_ID.industrial_gold.machine_features`
WHERE ingestion_date = CURRENT_DATE()
  AND machine_id = 'engine_001'
ORDER BY cycle ASC;
