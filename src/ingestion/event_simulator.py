"""Synthetic telemetry event simulator for Pub/Sub replay.

Replays historical NASA C-MAPSS rows as JSON events without RUL labels.
Supports dry-run stdout mode for local testing and live Pub/Sub publishing.
"""

from __future__ import annotations

import argparse
import json
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterator

from src.ingestion.batch_ingestion import ingest_cmapss_file
from src.pipelines.schemas import INFORMATIVE_SENSORS, OP_SETTING_COLS, STREAM_SCHEMA_VERSION


def row_to_event(row: dict, schema_version: str = STREAM_SCHEMA_VERSION) -> dict:
    """Build a canonical telemetry event payload with no target RUL label."""
    machine_id = row["machine_id"]
    cycle = int(row["cycle"])
    event = {
        "event_id": f"{machine_id}_cycle_{cycle}",
        "event_timestamp": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "machine_id": machine_id,
        "cycle": cycle,
        "schema_version": schema_version,
    }
    for col in (*OP_SETTING_COLS, *INFORMATIVE_SENSORS):
        if col in row and row[col] is not None:
            event[col] = float(row[col])
    return event


def generate_events(
    input_file: Path,
    machine_ids: list[str] | None = None,
    min_cycle: int = 1,
    max_cycle: int | None = None,
    limit: int | None = None,
) -> Iterator[dict]:
    """Yield deterministic telemetry events filtered by engine ID and cycle range."""
    df_valid, _, _ = ingest_cmapss_file(input_file)
    if df_valid.empty:
        return

    df = df_valid.sort_values(["cycle", "unit_number"]).copy()
    if machine_ids:
        df = df[df["machine_id"].isin(machine_ids)]
    df = df[df["cycle"] >= min_cycle]
    if max_cycle is not None:
        df = df[df["cycle"] <= max_cycle]
    if limit is not None:
        df = df.head(limit)

    for rec in df.to_dict(orient="records"):
        yield row_to_event(rec)


def publish_events(
    events: Iterator[dict],
    rate_per_sec: float = 5.0,
    dry_run: bool = True,
    project_id: str | None = None,
    topic: str = "machine-telemetry",
) -> int:
    """Publish generated events to Pub/Sub or print them in dry-run mode."""
    publisher = None
    topic_path = None
    if not dry_run:
        from google.cloud import pubsub_v1

        publisher = pubsub_v1.PublisherClient()
        topic_path = publisher.topic_path(project_id, topic)

    interval = 1.0 / rate_per_sec if rate_per_sec > 0 else 0.0
    sent = 0
    for event in events:
        payload = json.dumps(event).encode("utf-8")
        if dry_run:
            print(payload.decode("utf-8"))
        else:
            publisher.publish(topic_path, payload)
        sent += 1
        if interval > 0:
            time.sleep(interval)
    return sent


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Replay C-MAPSS rows as synthetic telemetry events.")
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--rate", type=float, default=5.0)
    parser.add_argument("--limit", type=int, default=10)
    parser.add_argument("--machines", nargs="*", default=None)
    parser.add_argument("--min-cycle", type=int, default=1)
    parser.add_argument("--max-cycle", type=int, default=None)
    parser.add_argument("--project", default=None)
    parser.add_argument("--topic", default="machine-telemetry")
    parser.add_argument("--live", action="store_true", help="Publish to Pub/Sub instead of stdout.")
    args = parser.parse_args()

    ev_iter = generate_events(
        args.input,
        machine_ids=args.machines,
        min_cycle=args.min_cycle,
        max_cycle=args.max_cycle,
        limit=args.limit,
    )
    count = publish_events(
        ev_iter,
        rate_per_sec=args.rate,
        dry_run=not args.live,
        project_id=args.project,
        topic=args.topic,
    )
    print(f"Published {count} synthetic events.")
