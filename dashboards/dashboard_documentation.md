# Looker Studio Dashboard Blueprint

Connect Looker Studio directly to the BigQuery **Gold** dataset (`industrial_gold`).

## Dashboard Pages & Visuals

| Area | BigQuery Source | Visuals / KPIs |
|------|-----------------|----------------|
| Fleet Overview | `machine_health_summary` | Scorecards: total monitored engines, WARNING count, CRITICAL count, average predicted RUL |
| Machine Detail | `machine_features`, `rul_predictions` | Filter by `machine_id`; time-series charts of key sensors (`sensor_2`, `sensor_3`, `sensor_4`, `sensor_11`), cycle progression, predicted RUL history |
| Risk Distribution | `machine_health_summary` | Bar/donut chart of engine counts by `health_status` (`HEALTHY`, `WARNING`, `CRITICAL`) |
| Data Ingestion | `pipeline_metrics` | Time-series of events received, processed, rejected, and deduplicated |
| Pipeline Operations | `pipeline_metrics` | Batch job duration, failure counts, latest run status table |
| Data Quality | `data_quality_errors` | Error count by `error_reason`, recent malformed records table |

## Health-Status Rules (Application Layer)
- **CRITICAL:** `predicted_rul_cycles <= 25.0`
- **WARNING:** `25.0 < predicted_rul_cycles <= 60.0`
- **HEALTHY:** `predicted_rul_cycles > 60.0`

These thresholds are illustrative application rules defined in `configs/*.yaml` and `src/api/health_service.py`.
