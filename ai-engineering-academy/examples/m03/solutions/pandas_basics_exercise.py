"""
Reference solution for the pandas-basics exercise (lesson m03/pandas-basics).

    python solutions/pandas_basics_exercise.py     (run from examples/m03)

Try the exercise before reading this. Each part prints its answer so you can compare.
"""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[3]   # examples/m03/solutions/ -> the academy root
PENGUINS = ROOT / "datasets" / "penguins.csv"


def main():
    df = pd.read_csv(PENGUINS, encoding="utf-8")

    print("== part 1: Adelie on Dream with bill_length_mm above 40 ==")
    mask = (df["species"] == "Adelie") & (df["island"] == "Dream") & (df["bill_length_mm"] > 40)
    via_query = df.query("species == 'Adelie' and island == 'Dream' and bill_length_mm > 40")
    print("by mask:", int(mask.sum()), "rows | by query:", len(via_query), "rows")
    print("bill lengths of those rows:", sorted(via_query["bill_length_mm"].tolist()))

    print("\n== part 2: bill_ratio = bill_length_mm / bill_depth_mm ==")
    ratio = df["bill_length_mm"] / df["bill_depth_mm"]
    print("the three highest ratios:")
    top = ratio.sort_values(ascending=False).head(3)
    for i, v in top.items():
        print(f"  row {i}: {v:.2f} ({df.loc[i, 'species']}, {df.loc[i, 'island']})")
    print("mean bill_ratio by species (three masks - the loop previews groupby in the next lesson):")
    for species in ["Adelie", "Gentoo", "Chinstrap"]:
        m = df["species"] == species
        print(f"  {species}: {float(ratio[m].mean()):.2f}")

    print("\n== part 3: island counts and shares ==")
    vc = df["island"].value_counts()
    print(vc.to_string())
    print("Biscoe share:", f"{vc['Biscoe'] / len(df):.3f}", "| via normalize:",
          round(float(df['island'].value_counts(normalize=True)['Biscoe']), 3))

    print("\n== part 4: the alignment puzzle ==")
    a = pd.Series([10, 20, 30], index=["mon", "tue", "wed"])
    b = pd.Series([1, 2], index=["tue", "thu"])
    print("a =", a.to_dict(), "| b =", b.to_dict())
    print("a + b aligns by label: tue has both (20+1=21), mon and wed have no partner -> NaN, thu too:")
    print((a + b).to_string())

    print("\n== part 5: loc vs iloc after sort_values ==")
    by_mass = df.sort_values("body_mass_g", ascending=False)
    print("heaviest penguin by POSITION (iloc[0]):", by_mass.iloc[0]["species"],
          int(by_mass.iloc[0]["body_mass_g"]), "g")
    print("row with LABEL 0 (loc[0]) is still the file's first row:", by_mass.loc[0]["species"],
          int(by_mass.loc[0]["body_mass_g"]), "g <- sort_values moved rows, labels moved WITH them")


if __name__ == "__main__":
    main()
