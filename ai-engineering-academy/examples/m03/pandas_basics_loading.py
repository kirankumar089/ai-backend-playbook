"""
Module 3, lesson pandas-basics - what read_csv actually does, and vectorised string/date ops.

    python pandas_basics_loading.py     (run from examples/m03)

read_csv has many parameters; four of them decide most real-world loads:
  encoding=    the file's character encoding. Without it, Python text mode uses a platform-dependent default.
  dtype=       force a column's type instead of guessing it from the first rows.
  parse_dates= columns to turn into real datetimes instead of strings.
  na_values=   extra strings to read as missing (NaN). Empty fields are NaN by default.

The demo file is built in memory with StringIO so the lesson can show the exact input text
and the parsed result side by side. .str and .dt are then used on real columns.
"""
from io import StringIO
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
PENGUINS = ROOT / "datasets" / "penguins.csv"

DEMO = """ticket,opened,channel,notes
T1,2026-03-14 09:12:00,email,ok
T2,2026-04-28 08:42:00,phone,
T3,2026-05-01 10:00:00,chat,N/A
T4,2026-05-02 11:30:00,email,ok
"""


def main():
    print("== the demo file, as it is on disk (four lines of text) ==")
    print(DEMO, end="")
    print("\n== read_csv without the four parameters ==")
    lazy = pd.read_csv(StringIO(DEMO))
    print(lazy.dtypes.to_string())
    print("opened is still a string; notes has one NaN (the empty field)")

    print("\n== read_csv with encoding, dtype, parse_dates and na_values ==")
    d = pd.read_csv(
        StringIO(DEMO),
        encoding="utf-8",
        dtype={"ticket": "str", "channel": "str"},
        parse_dates=["opened"],
        na_values=["N/A"],
    )
    print(d.dtypes.to_string())
    print(d.to_string(index=False))
    print("opened values are datetime64; N/A and the empty field are both NaN:", int(d["notes"].isna().sum()), "missing")

    print("\n== vectorised string ops: one expression, every row (.str) ==")
    df = pd.read_csv(PENGUINS, encoding="utf-8")
    print("species.str.len():", df["species"].str.len().unique().tolist())
    print("species.str.startswith('G').sum():", int(df["species"].str.startswith("G").sum()), "rows (Gentoo)")
    print("island.str.upper().value_counts().to_dict():", df["island"].str.upper().value_counts().to_dict())

    print("\n== vectorised date ops: one expression, every row (.dt) ==")
    opened = d["opened"]
    print("opened.dt.month:", opened.dt.month.tolist())
    print("opened.dt.day_name():", opened.dt.day_name().tolist())
    print("days since the first ticket:", (opened - opened.min()).dt.days.tolist())
    print("older than 2026-04-30:", int((opened < pd.Timestamp("2026-04-30")).sum()), "rows")


if __name__ == "__main__":
    main()
