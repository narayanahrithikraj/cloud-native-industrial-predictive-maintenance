"""Unit tests for synthetic event simulator and streaming validation."""

import json
from pathlib import Path
from src.ingestion.event_simulator import generate_events
from src.pipelines.streaming_pipeline import parse_and_validate_bytes
from src.pipelines.transforms import validate_stream_event

FIXTURE = Path("data/fixtures/sample_train_FD001.txt")


def test_simulator_excludes_rul_label():
    events = list(generate_events(FIXTURE, limit=5))
    assert len(events) == 5
    for ev in events:
        assert "rul" not in ev
        assert "RUL" not in ev
        ok, reason = validate_stream_event(ev)
        assert ok is True, reason


def test_streaming_rejects_leaked_rul_label():
    bad = {
        "event_id": "engine_001_cycle_10",
        "event_timestamp": "2026-12-26T10:30:00Z",
        "machine_id": "engine_001",
        "cycle": 10,
        "schema_version": "1.0",
        "rul": 42,
    }
    ok, reason = validate_stream_event(bad)
    assert ok is False
    assert reason == "forbidden_target_label_in_event"


def test_parse_and_validate_bad_json():
    valid, err = parse_and_validate_bytes(b"{not-valid-json")
    assert valid is None
    assert err is not None
    assert "json_decode_error" in err["error_reason"]


def test_parse_and_validate_valid_bytes():
    ev = list(generate_events(FIXTURE, limit=1))[0]
    valid, err = parse_and_validate_bytes(json.dumps(ev).encode("utf-8"))
    assert err is None
    assert valid is not None
    assert valid["event_id"] == ev["event_id"]
