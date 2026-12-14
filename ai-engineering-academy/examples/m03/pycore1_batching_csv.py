"""Stream the Meridian CSV in fixed-size batches using only the standard library."""
import csv
from collections import Counter
from itertools import batched
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "datasets" / "tickets_raw.csv"
BATCH_SIZE = 128


def ticket_rows(path):
    with path.open("r", newline="", encoding="utf-8") as source:
        yield from csv.DictReader(source)


def normalized_rows(rows):
    for row in rows:
        row["plan"] = row["plan"].strip().lower()
        yield row


def summarize_batches(path, batch_size=BATCH_SIZE):
    counts = Counter()
    rows_seen = 0
    batches_seen = 0
    last_batch_size = 0
    for batch in batched(normalized_rows(ticket_rows(path)), batch_size):
        batches_seen += 1
        last_batch_size = len(batch)
        for row in batch:
            counts[row["plan"]] += 1
            rows_seen += 1
    return rows_seen, batches_seen, last_batch_size, counts


if __name__ == "__main__":
    rows, batches, last_size, plan_counts = summarize_batches(DATA)
    print("rows streamed:", rows)
    print("batches:", batches)
    print("last batch size:", last_size)
    for plan, count in sorted(plan_counts.items()):
        print(f"{plan}: {count}")
    print("retained record batch: at most", BATCH_SIZE)
    print("method: CSV iterator -> normalization generator -> batched; no pandas")
