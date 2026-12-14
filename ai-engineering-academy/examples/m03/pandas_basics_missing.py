"""
Module 3, lesson pandas-basics - missing values are a DECISION, not a cleanup step.

    python pandas_basics_missing.py     (run from examples/m03)

Three honest choices for a missing value, shown on datasets/penguins.csv, and what each costs:
  dropna()   lose the row (or the column) - cheap, but you throw away the 5 columns that ARE known
  fillna(x)  invent a value - defensible only when x is defensible and you say you did it
  leave it   the value is genuinely unknown; most pandas reductions skip NaN by default
"""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
PENGUINS = ROOT / "datasets" / "penguins.csv"


def main():
    df = pd.read_csv(PENGUINS, encoding="utf-8")
    print("rows:", len(df), "| body_mass_g missing:", int(df["body_mass_g"].isna().sum()))

    print("\n== choice 1: dropna() with its defaults drops every row with ANY missing value ==")
    print("df.dropna() leaves:", len(df.dropna()), "rows of", len(df),
          "(the 11 rows missing only 'sex' are thrown away too)")
    print("df.dropna(subset=['body_mass_g']) leaves:", len(df.dropna(subset=["body_mass_g"])), "rows",
          "- only the rows whose mass is unknown")

    print("\n== choice 2: fillna() invents a value; the value is the decision ==")
    med = float(df["body_mass_g"].median())
    print("median body_mass_g:", med, "- filling the 2 missing masses with it is a guess you can defend and state")
    filled = df["body_mass_g"].fillna(med)
    print("after fillna(median): mean is", round(float(filled.mean()), 1), "g; it was", round(float(df["body_mass_g"].mean()), 1), "g")
    zero = df["body_mass_g"].fillna(0)
    print("after fillna(0): mean is", round(float(zero.mean()), 1), "g <- wrong by", round(float(df['body_mass_g'].mean()) - float(zero.mean()), 1),
          "g; a penguin of 0 g does not exist, so this invented data")

    print("\n== choice 3: leave it, and know what skips NaN ==")
    print("df['body_mass_g'].mean() skips NaN:", round(float(df['body_mass_g'].mean()), 1), "(mean of 342, not 344, values)")
    print("df.sum() and .mean() skip NaN; df['sex'] == 'MALE' never matches NaN:")
    print("count via == 'MALE':", int((df["sex"] == "MALE").sum()), "| count via eq: ", int(df["sex"].eq("MALE").sum()),
          "| rows missing sex:", int(df["sex"].isna().sum()))
    print("df['sex'].isna() is the only honest test for missing:", int(df["sex"].isna().sum()), "rows found")

    print("\n== what the frame says afterwards ==")
    print("df.info() Non-Null counts (unchanged by a fillna into a copy):")
    df.info()


if __name__ == "__main__":
    main()
