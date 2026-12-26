-- Silver -> Gold leakage-free rolling features (current and past cycles only).
CREATE OR REPLACE TABLE `PROJECT_ID.industrial_gold.machine_features`
PARTITION BY ingestion_date
CLUSTER BY machine_id AS
WITH stats AS (
  SELECT
    *,
    MAX(cycle) OVER (PARTITION BY machine_id) AS max_cycle
  FROM `PROJECT_ID.industrial_silver.clean_engine_telemetry`
)
SELECT
  event_id,
  machine_id,
  cycle,
  (max_cycle - cycle) AS rul,
  LEAST(max_cycle - cycle, 125) AS rul_capped,
  SAFE_DIVIDE(cycle, NULLIF(max_cycle, 0)) AS cycle_norm,
  op_setting_1,
  op_setting_2,
  op_setting_3,
  sensor_2,
  AVG(sensor_2) OVER w5 AS sensor_2_roll_mean_5,
  STDDEV_SAMP(sensor_2) OVER w5 AS sensor_2_roll_std_5,
  sensor_2 - LAG(sensor_2) OVER w_ord AS sensor_2_delta,
  sensor_3,
  AVG(sensor_3) OVER w5 AS sensor_3_roll_mean_5,
  sensor_4,
  AVG(sensor_4) OVER w5 AS sensor_4_roll_mean_5,
  sensor_7,
  AVG(sensor_7) OVER w5 AS sensor_7_roll_mean_5,
  sensor_11,
  AVG(sensor_11) OVER w5 AS sensor_11_roll_mean_5,
  sensor_12,
  AVG(sensor_12) OVER w5 AS sensor_12_roll_mean_5,
  ingestion_date
FROM stats
WINDOW
  w_ord AS (PARTITION BY machine_id ORDER BY cycle ASC),
  w5 AS (PARTITION BY machine_id ORDER BY cycle ASC ROWS BETWEEN 4 PRECEDING AND CURRENT ROW);
