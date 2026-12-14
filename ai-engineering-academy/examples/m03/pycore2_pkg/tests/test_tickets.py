"""Tests for meridian_core.tickets.

Run from the pycore2_pkg folder, with the package importable (installed, or
PYTHONPATH=src during development):
    python -m pytest tests -q
"""
import json

import pytest

from meridian_core import TicketFileError, count_by, load_jsonl, summarize


def write_tickets(tmp_path, records):
    p = tmp_path / "tickets.jsonl"
    p.write_text("".join(json.dumps(r) + "\n" for r in records), encoding="utf-8")
    return p


def test_roundtrip_counts_and_summary(tmp_path):
    p = write_tickets(tmp_path, [
        {"ticket_id": "T-1", "channel": "chat", "minutes": 2.5},
        {"ticket_id": "T-2", "channel": "chat", "minutes": 1.5},
        {"ticket_id": "T-3", "channel": "email", "minutes": 4.0},
    ])
    records = load_jsonl(p)
    assert len(records) == 3
    assert count_by(records, "channel") == {"chat": 2, "email": 1}
    assert summarize(records) == {"records": 3,
                                  "channels": {"chat": 2, "email": 1},
                                  "total_minutes": 8.0}


def test_malformed_line_reports_line_number_and_chains(tmp_path):
    p = tmp_path / "bad.jsonl"
    p.write_text('{"ok": 1}\nnot json\n', encoding="utf-8")
    with pytest.raises(TicketFileError) as excinfo:
        load_jsonl(p)
    assert excinfo.value.line_no == 2
    assert "line 2" in str(excinfo.value)
    assert isinstance(excinfo.value.__cause__, json.JSONDecodeError)


def test_missing_file_raises_oserror(tmp_path):
    with pytest.raises(OSError):
        load_jsonl(tmp_path / "nope.jsonl")
