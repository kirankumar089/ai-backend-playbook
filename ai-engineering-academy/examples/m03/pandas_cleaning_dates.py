"""
Module 3, lesson pandas-cleaning - the two date formats, and why guessing month-first is a trap.

    python pandas_cleaning_dates.py     (run from examples/m03)

created_at arrives in two formats, told apart by their separator, NOT by guessing:
  ISO style     "2026-03-14 09:12:00"   separator '-'
  day-first     "14/03/2026 09:12"      separator '/'
Guessing month-first for a '/' date silently corrupts some rows and errors on others.
This script measures the damage instead of assuming it.
"""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "datasets" / "tickets_raw.csv"


def main():
    raw = pd.read_csv(RAW, encoding="utf-8")
    s = raw["created_at"]

    print("== the two formats, told apart by the separator ==")
    iso = s.str.contains("-", regex=False)
    print("rows with '-' (ISO style):", int(iso.sum()), "| rows with '/' (day-first):", int((~iso).sum()))
    print("an ISO row:    ", s[iso].iloc[0])
    print("a day-first row:", s[~iso].iloc[0])

    print("\n== correct parse: decide by separator (what the finished pipeline does) ==")
    ok = pd.Series(pd.NaT, index=s.index, dtype="datetime64[ns]")
    ok[iso] = pd.to_datetime(s[iso], format="%Y-%m-%d %H:%M:%S")
    ok[~iso] = pd.to_datetime(s[~iso], format="%d/%m/%Y %H:%M")
    print("parsed rows:", int(ok.notna().sum()), "of", len(s), "| runs from", ok.min(), "to", ok.max())

    print("\n== the trap: parse every '/' row as month-first and measure the damage ==")
    slash = s[~iso]
    guessed = pd.to_datetime(slash, format="%m/%d/%Y %H:%M", errors="coerce")
    print("rows with day > 12 (cannot be a month) -> parse ERROR:", int(guessed.isna().sum()), "rows became NaT")
    both = guessed.notna()
    wrong = (ok[~iso][both] != guessed[both]).sum()
    print("rows that parsed but silently became a DIFFERENT date:", int(wrong))
    same = int(both.sum()) - int(wrong)
    print("rows where day == month so the swap happens to give the same date:", same)

    print("\n== one row, by hand ==")
    ex = pd.Series(["09/03/2026 14:59"])
    print("text        09/03/2026 14:59  means  9 March 2026 (day-first, how the file was written)")
    print("read as %m/%d       09/03  =  3 September 2026  <- six months wrong, no error anywhere")

    print("\n== .dt: once parsed, dates are columns of numbers ==")
    print("ok.dt.month.value_counts().sort_index().to_dict():", ok.dt.month.value_counts().sort_index().to_dict())
    print("ok.dt.day_name().value_counts().to_dict():", ok.dt.day_name().value_counts().to_dict())
    print("min-to-max span:", (ok.max() - ok.min()).days, "days")


if __name__ == "__main__":
    main()
