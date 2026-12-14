"""
Module 3, lesson pandas-cleaning - tests for data: asserting what "clean" means.

    python pandas_cleaning_verify.py    (run from examples/m03)

Cleaning is code, so it gets tests. The properties below are what "clean" MEANS for this dataset;
if any of them breaks, the pipeline changed and someone must look before any model uses the output.

The last check compares the plan counts with datasets/tickets_raw_truth.json - the file that
recorded what was planted in the data. It is the SPOILER file: reading it here is fine for a
verification we run after cleaning, but you should not open it before attempting the cleaning.
"""
import json
from pathlib import Path

import pandas as pd

from tickets_pipeline import load_raw, clean

ROOT = Path(__file__).resolve().parents[2]


def main():
    df, report = clean(load_raw())
    checks = [
        ("2,000 rows out (2,000 known tickets)", len(df) == 2000),
        ("ticket_id unique on every row", df["ticket_id"].is_unique),
        ("exactly three plan values", sorted(df["plan"].unique()) == ["enterprise", "free", "pro"]),
        ("no negative first_response_min left", int((df["first_response_min"] < 0).sum()) == 0),
        ("no satisfaction == 9 left", int((df["satisfaction"] == 9).sum()) == 0),
        ("every created_at parsed (no NaT)", int(df["created_at"].isna().sum()) == 0),
        ("satisfaction only 1..5 or missing", df["satisfaction"].dropna().between(1, 5).all()),
        ("open tickets have no resolution time",
         int(df.loc[df["status"] == "open", "resolution_hours"].notna().sum()) == 0),
    ]
    ok = True
    for name, passed in checks:
        ok &= passed
        print(("PASS " if passed else "FAIL ") + name)

    truth = json.loads((ROOT / "datasets" / "tickets_raw_truth.json").read_text(encoding="utf-8"))
    got = df["plan"].value_counts().to_dict()
    want = truth["true_plan_counts"]
    print("plan counts", got, "match the planted truth" if got == want else f"DIFFER from the planted truth {want}")
    ok &= got == want
    ids = report["unit_error_ticket_ids"]
    print("unit errors found:", len(ids), "| all 12 planted ids found:",
          sorted(ids) == sorted(truth["unit_error_ticket_ids"]))
    ok &= sorted(ids) == sorted(truth["unit_error_ticket_ids"])
    print("\nALL CHECKS PASSED" if ok else "\nSOME CHECKS FAILED")


if __name__ == "__main__":
    main()
