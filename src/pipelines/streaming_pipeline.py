"""Apache Beam streaming pipeline consuming simulated telemetry from Pub/Sub.

Handles JSON parsing, schema validation, DLQ/error routing, deduplication by event_id
within fixed event-time windows, and BigQuery writes.
"""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone

from src.pipelines.transforms import validate_stream_event


def parse_and_validate_bytes(raw_bytes: bytes) -> tuple[dict | None, dict | None]:
    """Parse raw Pub/Sub message bytes and validate schema."""
    now_iso = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    now_date = now_iso[:10]
    try:
        payload = json.loads(raw_bytes.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        return None, {
            "source_type": "streaming",
            "event_id": None,
            "machine_id": None,
            "error_reason": f"json_decode_error:{exc}",
            "raw_record": raw_bytes[:500].decode("utf-8", errors="replace"),
            "ingestion_timestamp": now_iso,
            "ingestion_date": now_date,
        }

    is_valid, reason = validate_stream_event(payload)
    if not is_valid:
        return None, {
            "source_type": "streaming",
            "event_id": payload.get("event_id") if isinstance(payload, dict) else None,
            "machine_id": payload.get("machine_id") if isinstance(payload, dict) else None,
            "error_reason": reason,
            "raw_record": json.dumps(payload)[:500],
            "ingestion_timestamp": now_iso,
            "ingestion_date": now_date,
        }

    payload["ingestion_timestamp"] = now_iso
    payload["event_date"] = str(payload["event_timestamp"])[:10]
    return payload, None


def run(argv: list[str] | None = None) -> None:
    import apache_beam as beam
    from apache_beam.options.pipeline_options import PipelineOptions, StandardOptions
    from apache_beam.transforms.window import FixedWindows

    parser = argparse.ArgumentParser()
    parser.add_argument("--input-subscription", required=True)
    parser.add_argument("--bq-silver-table", required=True, help="PROJECT:DATASET.TABLE")
    parser.add_argument("--bq-error-table", required=True, help="PROJECT:DATASET.TABLE")
    parser.add_argument("--window-seconds", type=int, default=60)
    known_args, pipeline_args = parser.parse_known_args(argv)

    options = PipelineOptions(pipeline_args)
    options.view_as(StandardOptions).streaming = True

    class ValidateEventDoFn(beam.DoFn):
        VALID_TAG = "valid"
        ERROR_TAG = "error"

        def process(self, raw_bytes: bytes):
            valid, err = parse_and_validate_bytes(raw_bytes)
            if valid is not None:
                yield beam.pvalue.TaggedOutput(self.VALID_TAG, valid)
            elif err is not None:
                yield beam.pvalue.TaggedOutput(self.ERROR_TAG, err)

    with beam.Pipeline(options=options) as p:
        results = (
            p
            | "ReadPubSub" >> beam.io.ReadFromPubSub(subscription=known_args.input_subscription)
            | "ValidateEvent" >> beam.ParDo(ValidateEventDoFn()).with_outputs(
                ValidateEventDoFn.VALID_TAG,
                ValidateEventDoFn.ERROR_TAG,
            )
        )

        # Deduplicate by event_id within each fixed window
        deduped = (
            results[ValidateEventDoFn.VALID_TAG]
            | "Window" >> beam.WindowInto(FixedWindows(known_args.window_seconds))
            | "KeyByEventId" >> beam.Map(lambda ev: (ev["event_id"], ev))
            | "GroupByEventId" >> beam.GroupByKey()
            | "TakeFirst" >> beam.Map(lambda kv: next(iter(kv[1])))
        )

        deduped | "WriteSilverBQ" >> beam.io.WriteToBigQuery(
            known_args.bq_silver_table,
            write_disposition=beam.io.BigQueryDisposition.WRITE_APPEND,
            create_disposition=beam.io.BigQueryDisposition.CREATE_NEVER,
        )

        results[ValidateEventDoFn.ERROR_TAG] | "WriteErrorsBQ" >> beam.io.WriteToBigQuery(
            known_args.bq_error_table,
            write_disposition=beam.io.BigQueryDisposition.WRITE_APPEND,
            create_disposition=beam.io.BigQueryDisposition.CREATE_NEVER,
        )


if __name__ == "__main__":
    run()
