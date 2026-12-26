# Dataset: NASA C-MAPSS (FD001)

This project uses the **NASA C-MAPSS** (Commercial Modular Aero-Propulsion System Simulation) turbofan engine degradation dataset, starting with the **FD001** subset.

> **Important Scope Note:** NASA C-MAPSS is *simulated* turbofan degradation data. The streaming component replays dataset rows as synthetic events — describe it as simulated telemetry, not a live industrial sensor installation.

## Source & Attribution
- **Repository:** NASA Prognostics Data Repository (PCoE)
- **URL:** https://ti.arc.nasa.gov/tech/dash/groups/pcoe/prognostic-data-repository/
- **Subset:** Turbofan Engine Degradation Simulation Data Set (`CMAPSSData.zip` → `train_FD001.txt`, `test_FD001.txt`, `RUL_FD001.txt`)

## Local Setup
Raw datasets are excluded from Git (`.gitignore`). Download `CMAPSSData.zip` from the NASA repository above and place the FD001 files in:

```text
data/raw/
├── train_FD001.txt
├── test_FD001.txt
└── RUL_FD001.txt
```

## File Schema (26 space-delimited columns, no header)
| Index | Column | Description |
|-------|--------|-------------|
| 1 | `unit_number` | Engine ID (integer) |
| 2 | `cycle` | Time in operating cycles (integer) |
| 3–5 | `op_setting_1..3` | Operational settings |
| 6–26 | `sensor_1..21` | Sensor measurements |

## Sample Fixtures
Small synthetic fixtures with the exact 26-column FD001 format live in `data/fixtures/` so unit tests run locally without downloading the full dataset or authenticating to Google Cloud.
