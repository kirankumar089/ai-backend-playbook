"""
Reference solution for the exercise in lesson m03/decorators-exceptions-files-json.

    python solutions/pycore2_decorators.py        (run from examples/m03)

It builds the "robust ticket loader" the exercise asks for:
  1. a @timed decorator that records the elapsed time of each call (no printing inside:
     a decorator that measures should not also decide how to report);
  2. a @retry decorator with exponential backoff and jitter, driven by a fake clock so
     the whole run is instant and deterministic;
  3. a line-by-line JSONL loader that skips and counts malformed lines instead of dying;
  4. a channel-count summary written as JSON with encoding="utf-8", then read back.

Data: data/pycore2_tickets.jsonl, 30 SYNTHETIC ticket records (from
datasets/tickets_clean.csv, see datasets/README.md) with one deliberately broken line.
"""
import functools
import json
import random
import tempfile
import time
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent           # examples/m03
DATA = HERE / "data" / "pycore2_tickets.jsonl"


# ------------------------------------------------------------------ part 1: timed
def timed(func):
    """Record elapsed seconds on func.last_elapsed; return the result unchanged."""
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        start = time.perf_counter()
        result = func(*args, **kwargs)
        wrapper.last_elapsed = time.perf_counter() - start
        return result
    wrapper.last_elapsed = 0.0
    return wrapper


# ------------------------------------------------------------------ part 2: retry
class FakeClock:
    def __init__(self):
        self.sleeps = []

    def sleep(self, seconds):
        self.sleeps.append(round(seconds, 3))


class TransientError(Exception):
    """A failure a retry can plausibly fix (network blip, 503, timeout)."""


def retry(*, attempts, base, factor, cap, clock, rng):
    def decorate(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            last = None
            for k in range(1, attempts + 1):
                try:
                    return func(*args, **kwargs)
                except TransientError as exc:
                    last = exc
                    if k == attempts:
                        break
                    limit = min(cap, base * factor ** (k - 1))
                    delay = rng() * limit
                    clock.sleep(delay)
            raise RuntimeError(f"gave up after {attempts} attempts") from last
        return wrapper
    return decorate


class FlakyReader:
    """Stands in for a file on a network share: fails the first 2 opens, then works."""

    def __init__(self, fail_times=2):
        self.remaining = fail_times

    def read_text(self):
        if self.remaining > 0:
            self.remaining -= 1
            raise TransientError(f"simulated share hiccup ({self.remaining} more)")
        return DATA.read_text(encoding="utf-8")


# ------------------------------------------------------- part 3: the robust loader
class TicketParseError(Exception):
    """A malformed line. Knows which file line it came from."""

    def __init__(self, line_no, line_text):
        super().__init__(f"line {line_no}: not valid JSON")
        self.line_no = line_no
        self.line_text = line_text


@timed
def load_tickets(source):
    """Return (records, skipped) - skipping a malformed line is a DECISION we count."""
    records, skipped = [], []
    for line_no, line in enumerate(source.splitlines(), start=1):
        if not line.strip():
            continue
        try:
            records.append(json.loads(line))
        except json.JSONDecodeError as exc:
            skipped.append(TicketParseError(line_no, line[:40]))
    return records, skipped


def count_channels(records):
    counts = Counter(r["channel"] for r in records)
    return dict(sorted(counts.items()))


# ------------------------------------------------------------- part 4: the summary
def write_summary(summary, path):
    path.write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def main():
    clock, rng = FakeClock(), random.Random(7).random
    reader = FlakyReader(fail_times=2)

    @retry(attempts=5, base=0.2, factor=2.0, cap=1.6, clock=clock, rng=rng)
    def read_with_retry():
        return reader.read_text()

    text = read_with_retry()
    print(f"part 1+2: read_with_retry() succeeded on attempt 3 "
          f"(2 simulated failures); fake sleeps: {clock.sleeps}")

    records, skipped = load_tickets(text)
    elapsed = load_tickets.last_elapsed
    print(f"part 3: {len(records)} records parsed, {len(skipped)} malformed line(s) skipped")
    for err in skipped:
        print(f"        skipped: {err} (text starts {err.line_text!r})")
    print(f"        load_tickets() took {elapsed:.6f} s (recorded by @timed)")

    summary = {"records": len(records), "skipped_lines": len(skipped),
               "channels": count_channels(records),
               "generated_from": "datasets/tickets_clean.csv (synthetic)"}
    print(f"part 4: summary = {json.dumps(summary, sort_keys=True)}")

    with tempfile.TemporaryDirectory() as d:
        out = Path(d) / "summary.json"
        write_summary(summary, out)
        back = json.loads(out.read_text(encoding="utf-8"))
        print("        wrote it to a temp file and read it back with "
              f"encoding='utf-8': round trip equal = {back == summary}")


if __name__ == "__main__":
    main()
