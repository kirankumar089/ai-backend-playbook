"""
Module 3, lesson pandas-cleaning - the fixes, each one a DECISION with a count to prove it happened.

    python pandas_cleaning_fixes.py     (run from examples/m03)

These are exactly the steps the finished pipeline (examples/m03/tickets_pipeline.py) consolidates;
the lesson walks this script first, then reads the pipeline's clean() as the record of the decisions.
Order matters: the unit-error test runs AFTER duplicates are gone and dates are parsed, so that a
duplicated ticket cannot vote twice on what is "typical" for its priority.
"""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "datasets" / "tickets_raw.csv"


def main():
    df = pd.read_csv(RAW, encoding="utf-8")
    print("rows in:", len(df))

    print("\n== fix 1: plan -> strip spaces, lower-case (decision: the 12 spellings are 3 plans) ==")
    df["plan"] = df["plan"].str.strip().str.lower()
    print("distinct plan values now:", df["plan"].nunique(), "| counts:", df["plan"].value_counts().to_dict())

    print("\n== fix 2: parse dates by separator, not by guess ==")
    iso = df["created_at"].str.contains("-", regex=False)
    out = pd.Series(pd.NaT, index=df.index, dtype="datetime64[ns]")
    out[iso] = pd.to_datetime(df.loc[iso, "created_at"], format="%Y-%m-%d %H:%M:%S")
    out[~iso] = pd.to_datetime(df.loc[~iso, "created_at"], format="%d/%m/%Y %H:%M")
    df["created_at"] = out
    print("unparsed rows left:", int(df["created_at"].isna().sum()))

    print("\n== fix 3: exact duplicate rows -> drop (decision: a double-submitted form) ==")
    before = len(df)
    df = df.drop_duplicates()
    print("dropped:", before - len(df), "rows")

    print("\n== fix 4: repeated ticket_id -> keep the first (decision: we cannot know which channel is right) ==")
    before = len(df)
    df = df.drop_duplicates(subset="ticket_id", keep="first")
    print("dropped:", before - len(df), "rows")

    print("\n== fix 5: negative first_response_min -> missing (decision: impossible, so it is not data) ==")
    neg = df["first_response_min"] < 0
    df.loc[neg, "first_response_min"] = float("nan")
    print("set to NaN:", int(neg.sum()), "rows on", df.loc[neg, "ticket_id"].nunique(), "distinct tickets")

    print("\n== fix 6: satisfaction == 9 -> missing (decision: sentinel for 'declined to answer') ==")
    declined = df["satisfaction"] == 9
    df.loc[declined, "satisfaction"] = float("nan")
    print("set to NaN:", int(declined.sum()), "rows")

    print("\n== fix 7: resolution_hours far above its priority's median -> divide by 60 (decision: minutes as hours) ==")
    typical = df.groupby("priority")["resolution_hours"].transform("median")
    print("median resolution_hours per priority:", df.groupby("priority")["resolution_hours"].median().round(1).to_dict())
    unit = df["resolution_hours"] > 10.0 * typical
    print("rows over 10x their priority's median:", int(unit.sum()), "tickets:",
          sorted(df.loc[unit, "ticket_id"].tolist()))
    df.loc[unit, "resolution_hours"] = df.loc[unit, "resolution_hours"] / 60
    print("max resolution_hours after the fix:", float(df["resolution_hours"].max()))

    print("\n== after all fixes ==")
    print("rows out:", len(df), "| distinct ticket ids:", df["ticket_id"].nunique())
    print("missing values that remain, on purpose:")
    for c, n in df.isna().sum().items():
        if n:
            print(f"  {c}: {int(n)}")


if __name__ == "__main__":
    main()
