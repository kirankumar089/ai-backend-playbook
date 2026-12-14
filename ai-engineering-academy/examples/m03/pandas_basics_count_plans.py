"""
Module 3, lesson pandas-basics - the same count, once in the standard library, once in pandas.

    python pandas_basics_count_plans.py     (run from examples/m03)

The iterators lesson (m03/iterators-generators-comprehensions) builds a streaming count over a CSV with
only the standard library: one row in memory at a time, a dict of counters. Here is that shape of code, and
next to it the two lines of pandas that do the same job on this 2,080-row file. Both print the same counts.
"""
import csv
from collections import Counter
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "datasets" / "tickets_raw.csv"


def stdlib_stream_count(path):
    """One row at a time: this shape of loop is what m03/iterators-generators-comprehensions teaches."""
    counts = Counter()
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            counts[row["plan"]] += 1
    return counts


def main():
    print("== standard library: stream the file, one row at a time ==")
    counts = stdlib_stream_count(RAW)
    for spelling, n in sorted(counts.items(), key=lambda kv: -kv[1]):
        print(f"  {spelling!r}: {n}")
    print("distinct spellings:", len(counts), "| total rows:", sum(counts.values()))

    print("\n== pandas: read the whole file into a frame, then one expression ==")
    df = pd.read_csv(RAW, encoding="utf-8")
    print(df["plan"].value_counts().to_string())
    print("distinct spellings:", df["plan"].nunique(), "| total rows:", len(df))


if __name__ == "__main__":
    main()
