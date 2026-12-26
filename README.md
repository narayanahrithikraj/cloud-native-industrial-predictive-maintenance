# Cloud-Native Industrial Data & Predictive Maintenance Platform

An end-to-end industrial data engineering and predictive maintenance portfolio project built on the **NASA C-MAPSS (FD001)** turbofan engine degradation dataset. It includes a working **local execution stack** (batch ingestion, validation, quarantine, deduplication, feature engineering, Random Forest vs. XGBoost RUL training, FastAPI serving, live monitoring dashboard, synthetic event simulator, and automated tests) alongside **cloud-ready Google Cloud deployment blueprints** (GCS, BigQuery Medallion SQL, Apache Beam/Dataflow, Vertex AI, Cloud Run, Looker Studio, and Terraform).

> **Scope & Honesty Notes**
> - **Simulated telemetry:** NASA C-MAPSS is *simulated* turbofan degradation data. The event simulator replays rows as synthetic JSON events, not a live industrial sensor network.
> - **Model-based indicators:** Predicted `NORMAL` / `WARNING` / `CRITICAL` health statuses are model-based estimates, not proof that a machine will fail.
> - **Deployment status:** The full local stack is built, tested, and verified. Google Cloud infrastructure files (`sql/`, `infra/terraform/`, `scripts/setup_gcp.sh`) are included as cloud-ready blueprints and were not deployed to avoid paid billing.

---

## Architecture

```mermaid
flowchart LR
  A["NASA C-MAPSS FD001"] --> B["Batch Ingestion & Validation"]
  C["Synthetic Event Simulator"] --> D["Streaming Schema Validator / DLQ"]
  B --> E["Feature Engineering (Leakage-Free)"]
  E --> F["RF Baseline & XGBoost Training"]
  F --> G["artifacts/model_v1/model.joblib"]
  G --> H["FastAPI Serving (PREDICTION_MODE=local)"]
  H --> I["Live Monitoring Dashboard (/) & Swagger (/docs)"]
  B -. "Cloud-ready blueprint" .-> J["GCS → Dataflow → BigQuery → Vertex AI → Cloud Run"]
```

---

## What Is Built & Verified Locally (₹0 Stack)

| Layer | Component | Status |
|-------|-----------|--------|
| Data Ingestion | `src/ingestion/batch_ingestion.py` — 26-column parsing, range checks, quarantine, `event_id` deduplication | Working & tested |
| Feature Engineering | `src/features/feature_engineering.py` — rolling mean/std, deltas, trends (current/past cycles only), constant-sensor drop | Working & tested |
| ML Pipeline | `src/models/train.py`, `evaluate.py` — engine-level split, Baseline Random Forest vs. XGBoost, MAE / RMSE / R² / NASA score | Working & tested |
| API Serving | `src/api/main.py`, `vertex_client.py` — FastAPI + Pydantic, structured JSON logs with correlation IDs, `local` / `mock` / `vertex` modes | Working & tested |
| Monitoring UI | `src/api/static/dashboard.html` — KPIs, sensor trend chart, health/risk bars, live event simulation toggle, live `POST /predict` | Working & live |
| Simulated Streaming | `src/ingestion/event_simulator.py`, `src/pipelines/streaming_pipeline.py` — no RUL target leakage, DLQ validation | Working & tested |
| Testing & CI | `tests/` (17 unit tests) + `.github/workflows/ci.yml` (`ruff`, `pytest`, Docker build) | Passing locally |

### Cloud-Ready Blueprints (Included, Not Deployed)
- **BigQuery Medallion SQL:** `sql/create_tables.sql` (Bronze/Silver/Gold partitioned by date & clustered by `machine_id`), `clean_telemetry.sql`, `build_features.sql`, `analytics_queries.sql` (with benchmark query)
- **Apache Beam Pipelines:** `src/pipelines/batch_pipeline.py` & `streaming_pipeline.py` (`DirectRunner` / `DataflowRunner`)
- **GCP Setup & IaC:** `scripts/setup_gcp.sh`, `scripts/upload_to_gcs.py`, `scripts/teardown_gcp.sh`, `infra/terraform/`
- **Containerization & BI:** `Dockerfile` (Cloud Run ready), `dashboards/dashboard_documentation.md` (Looker Studio blueprint)

---

## Model Evaluation Results

Paste your actual numbers from `artifacts/model_v1/evaluation_report.json` after running `train.py` on `data/raw/train_FD001.txt`:

| Model | MAE (cycles) | RMSE (cycles) | R² | NASA Score | Validation Rows |
|-------|--------------|---------------|----|------------|-----------------|
| Baseline Random Forest | _from report_ | _from report_ | _from report_ | _from report_ | _from report_ |
| XGBoost Regressor | _from report_ | _from report_ | _from report_ | _from report_ | _from report_ |

*(Regression metrics only—never report an accuracy percentage for RUL regression.)*

### Leakage Prevention Rules
- Train/validation split is performed at the **engine level (`unit_number`)**, never random row shuffling.
- Constant-sensor removal is fit strictly on the training partition.
- Rolling features use current and past cycles only.
- Streaming events (`validate_stream_event`) and API requests (`PredictionRequest`) explicitly reject payloads containing `rul`, `RUL`, or `rul_capped`.

---

## Quick Start (Windows PowerShell)

```powershell
# 1. Create and activate virtual environment
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# 2. Install dependencies & copy env template
pip install -r requirements.txt
Copy-Item .env.example .env

# 3. Run unit tests (17 tests, no cloud account needed)
python -m pytest -v

# 4. Run batch ingestion check (sample fixture)
python -m src.ingestion.batch_ingestion --input data/fixtures/sample_train_FD001.txt

# 5. Train models on NASA C-MAPSS FD001 (after downloading into data/raw/)
python -m src.models.train --input data/raw/train_FD001.txt --output-dir artifacts/model_v1
Get-Content artifacts/model_v1/evaluation_report.json

# 6. Start FastAPI + Live Dashboard using your real trained model
$env:PREDICTION_MODE = "local"
uvicorn src.api.main:app --reload --port 8001
```

Open in your browser:
- **Live Monitoring Dashboard:** `http://127.0.0.1:8001/`
- **Interactive Swagger UI:** `http://127.0.0.1:8001/docs`
- **Health Check:** `http://127.0.0.1:8001/health`

*(On macOS/Linux, activate the venv with `source .venv/bin/activate` and use `export PREDICTION_MODE=local`.)*

---

## Dataset Setup
Raw datasets are excluded from Git (`.gitignore`). Download `CMAPSSData.zip` from the [NASA Prognostics Data Repository](https://ti.arc.nasa.gov/tech/dash/groups/pcoe/prognostic-data-repository/) and place `train_FD001.txt`, `test_FD001.txt`, and `RUL_FD001.txt` inside `data/raw/`. Small synthetic fixtures live in `data/fixtures/` so unit tests run offline.

---

## API Endpoints

| Method | Endpoint | Purpose |
|--------|----------|---------|
| `GET` | `/` | Live monitoring dashboard UI |
| `GET` | `/health` | Readiness status, active prediction mode, and model version |
| `POST` | `/predict` | Validate features, return predicted RUL & condition indicator |
| `GET` | `/machines` | List monitored machine IDs |
| `GET` | `/machines/{machine_id}` | Current machine summary & condition indicator |
| `GET` | `/machines/{machine_id}/history` | Recent prediction history |
| `GET` | `/alerts` | Model-based `WARNING` / `CRITICAL` alerts |
| `GET` | `/metrics` | Operational & fleet summary metrics |

**Application Health-Status Thresholds** (`src/api/health_service.py`):
- `CRITICAL`: predicted RUL ≤ 25 cycles
- `WARNING`: 25 < predicted RUL ≤ 60 cycles
- `HEALTHY` / `NORMAL`: predicted RUL > 60 cycles

---

## Screenshots
Add screenshots in a `docs/screenshots/` folder and link them here:
- `docs/screenshots/dashboard.png` — Live Monitoring Dashboard (`http://127.0.0.1:8001/`)
- `docs/screenshots/swagger.png` — FastAPI Swagger UI (`http://127.0.0.1:8001/docs`)

---

## Security & Cost Controls
- `.env`, service-account keys, raw datasets, and trained model binaries are excluded via `.gitignore`.
- Never commit credentials or tokens.
- If deploying to GCP later, create a billing budget alert first (alerts notify only—they do not cap spend), deploy endpoints only for test windows, and run `scripts/teardown_gcp.sh` immediately afterward.

---

## License
MIT License — see `LICENSE`.
