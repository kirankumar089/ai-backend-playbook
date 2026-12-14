"""
Module 3, lesson pandas-basics - first contact with a DataFrame, on datasets/penguins.csv.

    python pandas_basics_tour.py        (run from examples/m03)

pandas 3.1.2. This script only LOOKS at the data; selection and reshaping are in pandas_basics_select.py,
the index itself in pandas_basics_index.py. Penguins are real data (source and licence: datasets/README.md).
"""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
PENGUINS = ROOT / "datasets" / "penguins.csv"


def banner(title):
    print(f"\n== {title} ==")


def main():
    banner("load")
    df = pd.read_csv(PENGUINS, encoding="utf-8")   # name the encoding: without it, text mode is platform-dependent
    print("shape (rows, columns):", df.shape)
    print(df.head(3).to_string())

    banner("columns and dtypes (strings are the str dtype in pandas 3, not object)")
    print(df.dtypes.to_string())

    banner("info()")
    df.info()

    banner("describe(): one summary per numeric column")
    print(df.describe().round(1).to_string())

    banner("value_counts(): the count of each distinct value")
    print(df["species"].value_counts().to_string())
    print("as shares (normalize=True):")
    print(df["species"].value_counts(normalize=True).round(3).to_string())

    banner("missing values, counted (step 1 of every missing-value decision)")
    print(df.isna().sum().to_string())
    print("rows with at least one missing value:", int(df.isna().any(axis=1).sum()), "of", len(df))


if __name__ == "__main__":
    main()
