"""
Module 3 REVIEW (m03review) - exercise 4: a pandas clean-up with an assert-based check.

    python solutions/m03review_pandas_check.py      (run from examples/m03)

The exercise: clean a small messy ticket frame with the pandas 3 patterns from
m03/pandas-basics and m03/pandas-cleaning, then verify the result with asserts
that FAIL loudly if the data is not what the code claims - not with prints
that merely say so. The frame below is synthetic, built in memory, with the
same kinds of damage the real tickets_raw.csv has: plan spellings, one exact
duplicate row, one repeated ticket_id, a negative response time and a
satisfaction sentinel.

Only taught operations: str.strip().str.lower(), drop_duplicates(),
df.loc[mask, col] = value (Copy-on-Write pandas 3 - chained assignment never
works), isna(), and a verification function full of asserts.
"""
import numpy as np
import pandas as pd

RAW_ROWS = [
    # ticket_id, created_at, plan,         first_response_min, satisfaction, status
    ("T-9001", "2026-03-01 09:00:00", "free",        284.5,           4.0, "closed"),
    ("T-9002", "2026-03-01 09:30:00", " Free ",       90.0,           5.0, "closed"),
    ("T-9003", "2026-03-01 10:00:00", "FREE",        120.0,           9.0, "closed"),   # sentinel
    ("T-9004", "2026-03-01 10:30:00", "pro",         -22.6,           3.0, "closed"),   # negative
    ("T-9005", "2026-03-01 11:00:00", "Pro",          45.0, np.nan,   "open"),
    ("T-9006", "2026-03-01 11:30:00", "PRO",          12.0,           2.0, "closed"),
    ("T-9007", "2026-03-01 12:00:00", "enterprise",  620.0,           1.0, "closed"),
    ("T-9007", "2026-03-01 12:00:00", "enterprise",  620.0,           1.0, "closed"),  # repeated id
    ("T-9008", "2026-03-01 12:30:00", "ENTERPRISE",   5.0,           4.0, "closed"),
    ("T-9008", "2026-03-01 12:30:00", "ENTERPRISE",   5.0,           4.0, "closed"),   # exact duplicate
    ("T-9009", "2026-03-01 13:00:00", "enterprise",  40.0,           5.0, "closed"),
    ("T-9009", "2026-03-01 13:00:00", "enterprise",  40.0,           5.0, "open"),     # same id, other channel row
]
COLUMNS = ["ticket_id", "created_at", "plan", "first_response_min", "satisfaction", "status"]


def clean(df):
    """The five decisions, each one the lesson taught. Returns a new frame."""
    out = df.copy()
    out["plan"] = out["plan"].str.strip().str.lower()          # spellings -> 3 plans
    out = out.drop_duplicates()                                # a double-submitted form
    out = out.drop_duplicates(subset="ticket_id", keep="first")  # keep the first id
    neg = out["first_response_min"] < 0                        # impossible -> missing
    out.loc[neg, "first_response_min"] = np.nan
    declined = out["satisfaction"] == 9                        # sentinel -> missing
    out.loc[declined, "satisfaction"] = np.nan
    return out.reset_index(drop=True)


def check(df):
    """Asserts, in the order the page lists them. Raises the moment one is false."""
    assert len(df) == 9, f"expected 9 rows (12 in, 1 exact duplicate, 2 repeated ids dropped), got {len(df)}"
    assert df["ticket_id"].is_unique, "ticket_id must be unique after cleaning"
    assert set(df["plan"]) == {"free", "pro", "enterprise"}, f"plans: {sorted(df['plan'].unique())}"
    assert not (df["first_response_min"] < 0).any(), "no negative response times may survive"
    assert not (df["satisfaction"] == 9).any(), "the sentinel 9 must not survive as a score"
    assert df["satisfaction"].isna().sum() == 2, "impossible values became NaN: 1 sentinel + 1 originally missing"
    expected_ids = ["T-9001", "T-9002", "T-9003", "T-9004", "T-9005",
                    "T-9006", "T-9007", "T-9008", "T-9009"]
    assert df["ticket_id"].tolist() == expected_ids, "row order must be input order"
    return len(df)


def main():
    raw = pd.DataFrame(RAW_ROWS, columns=COLUMNS)
    print("rows in:", len(raw), "| distinct plans:", raw["plan"].nunique(),
          "| distinct ids:", raw["ticket_id"].nunique())
    clean_df = clean(raw)
    print("rows out:", len(clean_df),
          "| distinct plans:", clean_df["plan"].nunique(),
          "| distinct ids:", clean_df["ticket_id"].nunique())
    print("plan counts:", clean_df["plan"].value_counts().to_dict())
    print()

    # the assert-based check: it either passes every line or it raises
    n = check(clean_df)
    print("check(clean_df): all asserts passed on", n, "rows")
    print("  1. 9 rows out, order preserved            PASS")
    print("  2. ticket_id unique                       PASS")
    print("  3. exactly three plan values              PASS")
    print("  4. no negative first_response_min         PASS")
    print("  5. no satisfaction == 9 left              PASS")
    print("  6. impossible values became NaN: 2       PASS")
    print()

    # an assert must FAIL on bad data: prove it on the raw frame
    try:
        check(raw)
        print("ERROR: check(raw) should have raised")
    except AssertionError as exc:
        print("check(raw) raises AssertionError as it should:")
        print(f"    AssertionError: {exc}")
    print()
    print("a print can be ignored; an assert cannot. That is why the data check is")
    print("assert-based: the pipeline stops the moment its claim about the data is false.")


if __name__ == "__main__":
    main()
