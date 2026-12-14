"""Load and summarise Meridian ticket records (JSON Lines).

This module is LIBRARY code, so it is strict: a malformed line raises
TicketFileError chained to the parse error, and the caller decides the policy.
(Compare the application-side loader from the decorators lesson, which skips
bad lines and reports them - same error handling, different policy decision.)
"""
import json
import logging
from collections import Counter
from pathlib import Path

logger = logging.getLogger(__name__)   # per-module logger; never log ticket text


class TicketFileError(RuntimeError):
    """A ticket file could not be read as JSON Lines. The line number is attached."""

    def __init__(self, line_no, detail):
        super().__init__(f"line {line_no}: {detail}")
        self.line_no = line_no


def load_jsonl(path):
    """Read a JSON Lines file strictly: any malformed line aborts the whole read.

    Raises TicketFileError (chained to the json.JSONDecodeError) with the line
    number, and propagates OSError if the file cannot be opened at all.
    """
    path = Path(path)
    records = []
    with path.open("r", encoding="utf-8") as f:      # encoding always named
        for line_no, line in enumerate(f, start=1):
            try:
                records.append(json.loads(line))
            except json.JSONDecodeError as exc:
                raise TicketFileError(line_no, f"not valid JSON ({exc.msg})") from exc
    logger.info("loaded %d records from %s", len(records), path.name)
    return records


def count_by(records, field):
    """Count records per value of `field`, sorted so output is deterministic."""
    return dict(sorted(Counter(r.get(field, "unknown") for r in records).items()))


def _as_number(value):
    """float(value) or None - a missing/blank minutes field simply contributes 0."""
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def summarize(records):
    """The one-dict summary Meridian reports for a set of ticket records."""
    channels = count_by(records, "channel")
    minutes = [m for m in (_as_number(r.get("minutes")) for r in records)
               if m is not None]
    return {"records": len(records), "channels": channels, "total_minutes": round(sum(minutes), 1)}
