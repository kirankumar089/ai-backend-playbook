"""
Module 3 / Meridian stage 1 - the cleaning pipeline for datasets/tickets_raw.csv.   SYNTHETIC data.

This is the single source of truth for "the cleaned tickets": the pandas lessons teach how to arrive at each step, and every
later lesson that needs clean tickets imports clean() from here instead of re-implementing it.

    python tickets_pipeline.py      cleans datasets/tickets_raw.csv, prints a report, writes datasets/tickets_clean.csv

Every step is a DECISION, recorded in the report, never a silent change:
  1. strip and lower-case the plan                                  (12 spellings of 3 plans)
  2. parse created_at: ISO "2026-03-14 09:12:00" or day-first "14/03/2026 09:12"   (decided by the separator, NOT by guessing)
  3. drop rows that are exact copies of an earlier row               (a double-submitted form)
  4. for a ticket_id that still repeats, KEEP THE FIRST row          (a policy choice: we cannot know which channel is right)
  5. negative first-response times -> missing                        (impossible; clock skew between two systems)
  6. satisfaction == 9 -> missing                                    (a sentinel for "declined to answer", not a score of 9)
  7. resolution time far above what is normal for the ticket's priority -> divided by 60   (minutes entered as hours)
Missing values that are meaningful are left missing: an open ticket has no resolution time yet.
"""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "datasets" / "tickets_raw.csv"
CLEAN = ROOT / "datasets" / "tickets_clean.csv"
UNIT_ERROR_RATIO = 10.0          # a closed ticket slower than 10 x the median for its priority is treated as minutes-entered-as-hours


def load_raw(path=RAW):
    return pd.read_csv(path, encoding="utf-8")


def parse_created_at(s):
    """Two formats, told apart by their separator. Guessing the order of a '/' date would misread 12/03 as 3 December."""
    iso = s.str.contains("-", regex=False)
    out = pd.Series(pd.NaT, index=s.index, dtype="datetime64[ns]")
    out[iso] = pd.to_datetime(s[iso], format="%Y-%m-%d %H:%M:%S")
    out[~iso] = pd.to_datetime(s[~iso], format="%d/%m/%Y %H:%M")
    return out


def clean(raw):
    """Return (clean_df, report). raw is the frame from load_raw(); it is not modified."""
    df = raw.copy()
    report = {"rows_in": len(df)}

    df["plan"] = df["plan"].str.strip().str.lower()
    df["subject"] = df["subject"].str.strip()
    df["created_at"] = parse_created_at(df["created_at"])

    before = len(df)
    df = df.drop_duplicates()
    report["exact_duplicate_rows_dropped"] = before - len(df)

    before = len(df)
    df = df.drop_duplicates(subset="ticket_id", keep="first")
    report["repeated_ticket_id_rows_dropped"] = before - len(df)

    neg = df["first_response_min"] < 0
    report["negative_first_response_set_missing"] = int(neg.sum())
    df.loc[neg, "first_response_min"] = float("nan")

    declined = df["satisfaction"] == 9
    report["satisfaction_9_set_missing"] = int(declined.sum())
    df.loc[declined, "satisfaction"] = float("nan")

    typical = df.groupby("priority")["resolution_hours"].transform("median")
    unit_error = df["resolution_hours"] > UNIT_ERROR_RATIO * typical
    report["unit_errors_divided_by_60"] = int(unit_error.sum())
    df.loc[unit_error, "resolution_hours"] = df.loc[unit_error, "resolution_hours"] / 60
    report["unit_error_ticket_ids"] = sorted(df.loc[unit_error, "ticket_id"])

    df = df.sort_values("created_at").reset_index(drop=True)
    report["rows_out"] = len(df)
    report["missing_after"] = {c: int(n) for c, n in df.isna().sum().items() if n}
    return df, report


def main():
    df, report = clean(load_raw())
    print(f"rows in {report['rows_in']}, rows out {report['rows_out']}")
    for k, v in report.items():
        if k not in ("rows_in", "rows_out", "unit_error_ticket_ids", "missing_after"):
            print(f"  {k}: {v}")
    print("missing values left (these are meaningful or unknowable, so they stay missing):")
    for c, n in report["missing_after"].items():
        print(f"  {c}: {n}")
    print("plans:", df["plan"].value_counts().to_dict())
    print("created_at runs from", df["created_at"].min(), "to", df["created_at"].max())
    df.to_csv(CLEAN, index=False, encoding="utf-8")
    print(f"wrote {len(df)} rows to {CLEAN.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
