"""Unit tests for batch ingestion, parsing, validation, and quarantine."""

from pathlib import Path
from src.ingestion.batch_ingestion import ingest_cmapss_file
from src.pipelines.transforms import deduplicate_by_event_id, parse_cmapss_line

FIXTURE = Path("data/fixtures/sample_train_FD001.txt")


def test_parse_valid_line():
    line = FIXTURE.read_text(encoding="utf-8").splitlines()[0]
    valid, err = parse_cmapss_line(line, source_file="sample_train_FD001.txt")
    assert err is None
    assert valid is not None
    assert valid["machine_id"] == "engine_001"
    assert valid["cycle"] == 1
    assert valid["event_id"] == "engine_001_cycle_1"


def test_parse_malformed_line_quarantined():
    valid, err = parse_cmapss_line("1 2 0.001 bad_row")
    assert valid is None
    assert err is not None
    assert "expected_26_columns" in err["error_reason"]


def test_deduplicate_by_event_id():
    recs = [
        {"event_id": "engine_001_cycle_1", "cycle": 1},
        {"event_id": "engine_001_cycle_1", "cycle": 1},
        {"event_id": "engine_001_cycle_2", "cycle": 2},
    ]
    unique, dups = deduplicate_by_event_id(recs)
    assert len(unique) == 2
    assert dups == 1


def test_ingest_fixture():
    df_valid, df_err, metrics = ingest_cmapss_file(FIXTURE)
    assert len(df_valid) == 225
    assert len(df_err) == 0
    assert metrics["rows_processed"] == 225
    assert metrics["rows_invalid"] == 0
