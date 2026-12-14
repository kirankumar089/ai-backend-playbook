"""
Module 3, lesson pandas-cleaning - step 1: SPOT the problems before fixing anything.

    python pandas_cleaning_spot.py      (run from examples/m03)

On datasets/tickets_raw.csv (Meridian stage 1's dirty export, SYNTHETIC). The rule of the lesson:
no fix until the evidence for that fix is on the screen. Each section below is one piece of evidence.
"""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "datasets" / "tickets_raw.csv"


def main():
    raw = pd.read_csv(RAW, encoding="utf-8")
    print("== what arrived ==")
    print("shape:", raw.shape)
    print("created_at dtype after a plain read_csv:", raw["created_at"].dtype, "<- text, not dates")

    print("\n== evidence 1: how many spellings does 'plan' have? ==")
    print("distinct values:", raw["plan"].nunique())
    print(raw["plan"].value_counts().to_string())
    messy = raw["plan"] != raw["plan"].str.strip().str.lower()
    print("rows whose plan is not already clean:", int(messy.sum()), "of", len(raw))

    print("\n== evidence 2: duplicated rows ==")
    print("rows that are an exact copy of an earlier row:", int(raw.duplicated().sum()))
    once = raw.drop_duplicates()
    print("after dropping exact copies:", len(once), "rows; ticket_id now repeats on",
          int(once.duplicated(subset="ticket_id").sum()), "rows")
    dup_ids = once.loc[once.duplicated(subset="ticket_id", keep=False), :].sort_values("ticket_id")
    print("one repeated id, both rows (same id, different channel):")
    print(dup_ids.head(2).to_string(index=False))

    print("\n== evidence 3: impossible values ==")
    neg = raw["first_response_min"] < 0
    print("negative first_response_min:", int(neg.sum()), "rows on",
          raw.loc[neg, "ticket_id"].nunique(), "distinct tickets")
    print(raw.loc[neg, ["ticket_id", "first_response_min"]].to_string(index=False))

    print("\n== evidence 4: a sentinel hiding among real answers ==")
    print(raw["satisfaction"].value_counts(dropna=False).sort_index().to_string())
    print("(the scale in our system is 1 to 5; a value of 9 cannot be a score)")

    print("\n== evidence 5: values that are too big for their unit ==")
    d = raw["resolution_hours"]
    print("median:", float(d.median()), "| 99th percentile:", round(float(d.quantile(0.99)), 1),
          "| max:", float(d.max()), "<- the max is", round(float(d.max()) / float(d.median()), 0), "times the median")
    top = d.sort_values(ascending=False).head(6)
    print("largest 6 (hours):", top.tolist())

    print("\n== evidence 6: what is missing, and is it the same KIND of missing? ==")
    print(raw.isna().sum().to_string())
    open_tickets = raw["status"] == "open"
    print("open tickets (no resolution yet):", int(open_tickets.sum()))
    print("resolution_hours missing on CLOSED tickets:", int((raw["resolution_hours"].isna() & ~open_tickets).sum()),
          "<- these would be strange; on open tickets they are expected")


if __name__ == "__main__":
    main()
