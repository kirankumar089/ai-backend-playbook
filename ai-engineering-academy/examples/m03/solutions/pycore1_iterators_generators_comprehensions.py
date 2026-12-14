"""Exercise solution: stream raw CSV and count rows per normalized plan."""
import csv
from collections import Counter
from itertools import batched
from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]
DATA = ROOT / "datasets" / "tickets_raw.csv"


def count_plans(path):
    counts = Counter()
    rows_seen = 0
    with path.open("r", newline="", encoding="utf-8") as source:
        for batch in batched(csv.DictReader(source), 128):
            for row in batch:
                counts[row["plan"].strip().lower()] += 1
                rows_seen += 1
    return rows_seen, counts


if __name__ == "__main__":
    rows_seen, counts = count_plans(DATA)
    print("rows:", rows_seen)
    for plan, count in sorted(counts.items()):
        print(f"{plan}: {count}")
    print("pandas: not used")
