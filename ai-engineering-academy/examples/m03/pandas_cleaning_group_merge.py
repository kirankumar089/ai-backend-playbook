"""
Module 3, lesson pandas-cleaning - grouping, merging and time buckets on the cleaned tickets.

    python pandas_cleaning_group_merge.py   (run from examples/m03)

Uses clean() from the finished pipeline (tickets_pipeline.py) so these numbers describe the
same cleaned frame every later lesson imports.

  groupby + agg     one row per group, with aggregate(s) of your choice        ~ GROUP BY
  transform         a per-group number broadcast back to every row of the group  (no shape change)
  pivot_table       groups on two axes at once
  crosstab          counts on two axes (a special pivot_table)
  merge             join two frames on a key                                     ~ SQL JOIN
  resample          bucket a datetime index into fixed windows (weeks here)
"""
import pandas as pd

from tickets_pipeline import load_raw, clean


def customers_table():
    """A tiny CRM export for the merge demo. C0002 appears twice on purpose (a stale duplicate row)."""
    return pd.DataFrame(
        {
            "customer_id": ["C0001", "C0002", "C0002", "C0003"],
            "company": ["Alpha Ltd", "Beta GmbH", "Beta GmbH (old record)", "Gamma Inc"],
            "manager": ["Priya", "Jonas", "Jonas", "Mei"],
        }
    )


def main():
    df, _ = clean(load_raw())

    print("== groupby + named aggregation (GROUP BY plan, computing two columns) ==")
    by_plan = df.groupby("plan").agg(
        tickets=("ticket_id", "count"),
        median_response_min=("first_response_min", "median"),
        median_resolution_h=("resolution_hours", "median"),
    )
    print(by_plan.round(1).to_string())

    print("\n== transform: a per-group median on EVERY row (same shape as the frame) ==")
    typical = df.groupby("priority")["resolution_hours"].transform("median")
    print("rows:", len(df), "| typical (per row) has", len(typical), "values | first 3:",
          typical.head(3).round(1).tolist())
    print("the median each row's priority implies, as a small table:")
    print(df.groupby("priority")["resolution_hours"].median().round(1).to_string())

    print("\n== pivot_table: two groupings at once (median first response) ==")
    pv = df.pivot_table(values="first_response_min", index="plan", columns="priority", aggfunc="median")
    print(pv.round(0).to_string())

    print("\n== crosstab: counts of plan x channel ==")
    print(pd.crosstab(df["plan"], df["channel"]).to_string())

    print("\n== merge: joining a customers table (SQL JOIN) ==")
    cust = customers_table()
    tickets = df[df["customer_id"].isin(cust["customer_id"])]
    merged = tickets.merge(cust, on="customer_id", how="left")
    print("customers:", len(cust), "rows | tickets of those customers:", len(tickets))
    print("after the join:", len(merged), "rows <- MORE tickets than went in")
    doubled = merged[merged.duplicated(subset="ticket_id", keep=False)]
    print("the 5 tickets that now appear twice:")
    print(doubled.head(4)[["ticket_id", "customer_id", "company", "manager"]].to_string(index=False))
    try:
        tickets.merge(cust, on="customer_id", how="left", validate="many_to_one")
    except Exception as e:
        print("validate='many_to_one' raises:", type(e).__name__, "-", str(e).splitlines()[0])
    good = cust.drop_duplicates(subset="customer_id")
    print("after fixing the customer table:", len(tickets.merge(good, on="customer_id", how="left")), "rows for",
          len(tickets), "tickets")

    print("\n== resample: tickets per week ==")
    weekly = df.resample("W", on="created_at").size()
    print(weekly.to_string())
    print("weeks:", len(weekly), "| mean per week:", round(float(weekly.mean()), 1),
          "| weekday rows:", int(df["created_at"].dt.day_of_week.lt(5).sum()),
          "of", len(df),
          "| last bucket (2026-05-10) is partial: the data ends 2026-05-04")


if __name__ == "__main__":
    main()
