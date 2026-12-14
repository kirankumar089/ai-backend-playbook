"""
Module 3 REVIEW (m03review) - exercise 1: a generator pipeline over the raw tickets.

    python solutions/m03review_generator_pipeline.py      (run from examples/m03)

The exercise: count CLOSED tickets by plan in datasets/tickets_raw.csv WITHOUT
loading the file into memory. The pipeline is three generator stages
(csv.DictReader -> normalise -> filter) consumed by a Counter, and an
itertools.islice proves the chain is lazy: it yields rows while the file is
still being read, and the count continues exactly where the preview stopped.

Everything here was taught in m03/iterators-generators-comprehensions:
generators pause at yield, comprehensions are eager, islice slices an
iterator, csv wants encoding="utf-8" and newline="", pathlib joins paths.
Deterministic: no randomness, no clock, plain ASCII.
"""
import csv
from collections import Counter
from itertools import islice
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
RAW = ROOT / "datasets" / "tickets_raw.csv"


def rows(path):
    """Yield one dict per row. The generator body (including open()) runs only
    when something asks for the first row - that is what 'lazy' means."""
    with open(path, encoding="utf-8", newline="") as f:
        yield from csv.DictReader(f)


def normalise(row):
    """One cleaned field per row: strip and lower-case the plan (the 12 raw
    spellings are 3 plans)."""
    return {"ticket_id": row["ticket_id"],
            "plan": row["plan"].strip().lower(),
            "status": row["status"]}


def make_pipeline():
    """A fresh, unconsumed pipeline. A generator can be read once only, so the
    counting pass and the raw-totals pass each build their own."""
    return (r for r in (normalise(row) for row in rows(RAW)) if r["status"] == "closed")


def main():
    # ---- 1. laziness proof: pull two rows out, then keep counting ----------
    closed = make_pipeline()
    preview = list(islice(closed, 2))
    print("the pipeline yields its first two closed rows the moment islice pulls;")
    print("the file is still open, and nothing else has been read:")
    for r in preview:
        print("   ", r["ticket_id"], r["plan"])

    # islice did NOT consume the generator: the counter picks up where it stopped
    counts = Counter(r["plan"] for r in closed)
    for plan in preview:                      # count the two previewed rows too
        counts[plan["plan"]] += 1
    print()
    print("closed tickets by plan (raw spellings normalised on the way through):")
    for plan in sorted(counts):
        print(f"    {plan:<11} {counts[plan]}")
    print("    total closed:", sum(counts.values()))

    # ---- 2. the filter is honest: every row in, closed or not --------------
    all_rows = Counter(r["plan"] for r in (normalise(row) for row in rows(RAW)))
    print()
    print("all rows by plan (no filter):", dict(sorted(all_rows.items())))
    print("open tickets (not in the count above):",
          sum(all_rows.values()) - sum(counts.values()))
    print()
    print("note: the raw file counts every row as it stands - duplicated rows and")
    print("repeated ids are still in there. Counting and cleaning are different jobs")
    print("(the Meridian checkpoint below is the cleaning one).")


if __name__ == "__main__":
    main()
