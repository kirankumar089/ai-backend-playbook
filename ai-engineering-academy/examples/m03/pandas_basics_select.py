"""
Module 3, lesson pandas-basics - selecting rows and columns, and deriving new ones.

    python pandas_basics_select.py      (run from examples/m03)

The SQL-flavoured summary the lesson builds on:
  df['col']                  one column            ~ SELECT col
  df.loc[labels, cols]       rows by LABEL         ~ WHERE, but by row label
  df.iloc[positions, cols]   rows by POSITION      ~ OFFSET/LIMIT thinking
  df[mask]                   rows passing a test   ~ WHERE
  df.query('...')            the same, as a string
"""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
PENGUINS = ROOT / "datasets" / "penguins.csv"


def banner(title):
    print(f"\n== {title} ==")


def main():
    df = pd.read_csv(PENGUINS, encoding="utf-8")

    banner("one column is a Series")
    species = df["species"]
    print("type(df['species']):", type(species).__name__)
    print("species dtype:", species.dtype, "| name:", species.name, "| len:", len(species))
    print("df.columns.tolist():", df.columns.tolist())

    banner("select rows: loc by label, iloc by position")
    print("df.loc[0, 'species']:", df.loc[0, "species"], "| df.iloc[0, 0]:", df.iloc[0, 0])
    print("df.loc[10:12, ['species', 'body_mass_g']] (labels 10..12, INCLUSIVE):")
    print(df.loc[10:12, ["species", "body_mass_g"]].to_string())
    print("df.iloc[10:13, [0, 5]] (positions 10..12, end EXCLUSIVE):")
    print(df.iloc[10:13, [0, 5]].to_string())

    banner("select rows: a boolean mask")
    mask = df["species"] == "Gentoo"
    print("mask head:", mask.head(3).tolist(), "... (a Series of True/False, one per row)")
    print("Gentoo rows:", int(mask.sum()), "of", len(df))
    heavy = df[mask & (df["body_mass_g"] > 5500)]
    print("Gentoo over 5500 g:", len(heavy), "rows; lightest of them:", float(heavy["body_mass_g"].min()), "g")

    banner("query(): the same thing in one string")
    q = df.query("species == 'Gentoo' and body_mass_g > 5500")
    print("query rows:", len(q), "(same answer as the mask)")

    banner("derived column and sort_values")
    df["body_mass_kg"] = df["body_mass_g"] / 1000
    top = df.sort_values("body_mass_kg", ascending=False).head(3)
    print("heaviest 3 penguins (species, mass in kg):")
    print(top[["species", "island", "body_mass_kg"]].to_string(index=False))
    df = df.drop(columns="body_mass_kg")   # tidy up: the frame is ours to change


if __name__ == "__main__":
    main()
