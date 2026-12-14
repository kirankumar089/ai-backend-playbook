"""
Module 3 REVIEW (m03review) - the Meridian checkpoint.

    python solutions/m03review_checkpoint.py      (run from examples/m03)

The exercise: rebuild datasets/tickets_clean.csv from datasets/tickets_raw.csv
WITHOUT looking at examples/m03/tickets_pipeline.py, using only what
m03/pandas-cleaning taught: spot the damage, decide each fix, and state every
decision. tickets_pipeline is imported ONLY at the end, to compare the result
with the pipeline's own output - the point of a checkpoint is that two people
who read the same lessons land on the same data.

SYNTHETIC data (see datasets/make_tickets_raw.py); the numbers below are what
this script printed when captured, not promises about other files.

Deterministic: no randomness, no clock; plain ASCII.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
RAW = ROOT / "datasets" / "tickets_raw.csv"
UNIT_ERROR_RATIO = 10.0     # >10x the priority's median => minutes entered as hours


def load_raw():
    return pd.read_csv(RAW, encoding="utf-8")


def parse_created_at(s):
    """Two formats, told apart by the SEPARATOR, never by guessing the order:
    '-' means ISO, '/' means day-first. Guessing month-first misreads 09/03 as
    3 September (the lesson measured: 99 rows error out, 65 silently move)."""
    iso = s.str.contains("-", regex=False)
    out = pd.Series(pd.NaT, index=s.index, dtype="datetime64[ns]")
    out.loc[iso] = pd.to_datetime(s[iso], format="%Y-%m-%d %H:%M:%S")
    out.loc[~iso] = pd.to_datetime(s[~iso], format="%d/%m/%Y %H:%M")
    return out


def clean_tickets(raw):
    """The seven decisions, each one taught in m03/pandas-cleaning."""
    df = raw.copy()
    df["plan"] = df["plan"].str.strip().str.lower()          # 12 spellings -> 3 plans
    df["subject"] = df["subject"].str.strip()                # stray spaces (the cleaning
                                                              # lesson's exercise pointed here)
    df["created_at"] = parse_created_at(df["created_at"])    # by separator
    df = df.drop_duplicates()                                # double-submitted forms
    df = df.drop_duplicates(subset="ticket_id", keep="first")  # keep the first
    neg = df["first_response_min"] < 0
    df.loc[neg, "first_response_min"] = np.nan               # impossible -> missing
    declined = df["satisfaction"] == 9
    df.loc[declined, "satisfaction"] = np.nan                # sentinel -> missing
    typical = df.groupby("priority")["resolution_hours"].transform("median")
    unit_error = df["resolution_hours"] > UNIT_ERROR_RATIO * typical
    unit_ids = sorted(df.loc[unit_error, "ticket_id"])
    df.loc[unit_error, "resolution_hours"] = df.loc[unit_error, "resolution_hours"] / 60
    df = df.sort_values("created_at").reset_index(drop=True)
    return df, unit_ids


def check(df, unit_ids):
    """The four checkpoint checks plus the invariants the lessons established.
    Asserts: a false claim about the data stops the script."""
    assert len(df) == 2000, f"expected 2000 rows, got {len(df)}"
    assert df["ticket_id"].nunique() == 2000 and df["ticket_id"].is_unique
    assert set(df["plan"].unique()) == {"free", "pro", "enterprise"}
    assert not (df["first_response_min"] < 0).any()
    assert df["created_at"].notna().all()                    # every date parsed
    assert len(unit_ids) == 12                               # the unit errors
    assert df.loc[df["status"] == "open", "resolution_hours"].isna().all()
    return True


def main():
    raw = load_raw()
    print("rows in:", len(raw))
    mine, unit_ids = clean_tickets(raw)

    # recompute the report numbers the way the cleaning lesson did
    dedup = raw.drop_duplicates().drop_duplicates(subset="ticket_id", keep="first")
    raw_dups = len(raw) - len(raw.drop_duplicates())
    repeat_after = len(raw.drop_duplicates()) - len(dedup)
    neg_rows = int((dedup["first_response_min"] < 0).sum())
    sat9_rows = int((dedup["satisfaction"] == 9).sum())
    print("decisions taken (all from m03/pandas-cleaning):")
    print(f"  exact duplicate rows dropped: {raw_dups}")
    print(f"  repeated ticket_id rows dropped: {repeat_after}")
    print(f"  negative first-response rows -> missing: {neg_rows}")
    print(f"  satisfaction == 9 rows -> missing (after dedup): {sat9_rows}")
    print(f"  unit errors divided by 60: {len(unit_ids)} tickets")
    print("  unit-error ticket ids:", ", ".join(unit_ids))
    print("rows out:", len(mine))
    print("plan counts:", mine["plan"].value_counts().to_dict())
    print("created_at runs from", mine["created_at"].min(), "to", mine["created_at"].max())
    print()

    check(mine, unit_ids)
    print("checkpoint checks:")
    print("  PASS 2,000 rows out, ticket_id unique on every row")
    print("  PASS no negative first_response_min left")
    print("  PASS exactly three plan values")
    print("  PASS 12 unit errors found and divided by 60")
    print("  PASS every created_at parsed, open tickets have no resolution time")
    print()

    # ---- compare with the shared pipeline (imported only for the comparison) --
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))   # examples/m03
    from tickets_pipeline import load_raw as pipe_load, clean as pipe_clean
    ref, report = pipe_clean(pipe_load())
    same = mine.equals(ref)
    print("compared with tickets_pipeline.clean():", "IDENTICAL frames" if same else "DIFFERENT")
    if not same:
        key = "ticket_id"
        m = mine.set_index(key).sort_index()
        r = ref.set_index(key).sort_index()
        diff_cells = (m != r) & ~(m.isna() & r.isna())
        print("  differing cells:", int(diff_cells.to_numpy().sum()))
        raise SystemExit(1)
    print("(two independent readers of the same lessons landed on the same data)")


if __name__ == "__main__":
    main()
