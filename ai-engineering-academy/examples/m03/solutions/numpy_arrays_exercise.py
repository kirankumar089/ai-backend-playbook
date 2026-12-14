"""Reference exercise: use arrays to summarize first response times in clean tickets."""
import csv
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]


def main():
    path = ROOT / "datasets" / "tickets_clean.csv"
    with path.open("r", encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    values = np.array([
        float(row["first_response_min"]) if row["first_response_min"] else np.nan
        for row in rows
    ])
    present = values[~np.isnan(values)]
    print("rows:", len(values))
    print("missing:", int(np.isnan(values).sum()))
    print("mean of present values:", round(float(np.mean(present)), 3))
    print("median of present values:", round(float(np.median(present)), 3))
    print("slow responses (at least 60 minutes):", int((present >= 60).sum()))


if __name__ == "__main__":
    main()
