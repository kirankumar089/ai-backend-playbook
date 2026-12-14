"""Count normalized plan values one CSV row at a time; standard library only."""
import csv
from collections import Counter
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "datasets" / "tickets_raw.csv"


def count_plans(path):
    counts = Counter()
    rows = 0
    with path.open("r", newline="", encoding="utf-8") as csv_file:
        for row in csv.DictReader(csv_file):
            counts[row["plan"].strip().lower()] += 1
            rows += 1
    return rows, counts


if __name__ == "__main__":
    row_count, plan_counts = count_plans(DATA)
    print("rows:", row_count)
    for plan, count in sorted(plan_counts.items()):
        print(f"{plan}: {count}")
    print("method: csv.DictReader; one row at a time; no pandas")
