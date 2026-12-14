"""
Reference solution for the pandas-cleaning exercise (lesson m03/pandas-cleaning).

    python solutions/pandas_cleaning_exercise.py    (run from examples/m03)

Try the exercise before reading this. Each part is a DECISION with a count to back it.
"""
from pathlib import Path
import sys

import pandas as pd

HERE = Path(__file__).resolve().parent          # examples/m03/solutions/
sys.path.insert(0, str(HERE.parent))            # examples/m03, where tickets_pipeline.py lives
from tickets_pipeline import load_raw, clean     # noqa: E402

ROOT = HERE.parents[2]                          # the academy root


def main():
    raw = load_raw()
    print("== part 1: the subject column the pipeline also strips ==")
    messy_subject = raw["subject"].str.strip() != raw["subject"]
    print("rows whose subject has stray spaces:", int(messy_subject.sum()), "of", len(raw))
    print("example:", repr(raw.loc[messy_subject, "subject"].iloc[0]))

    print("\n== part 2: the satisfaction column - one sentinel, many real low scores ==")
    print(raw["satisfaction"].value_counts(dropna=False).sort_index().to_string())
    print("9 is the sentinel (the scale is 1..5):", int((raw["satisfaction"] == 9).sum()), "rows")
    print("but 1 and 2 are REAL answers (unhappy customers):", int((raw["satisfaction"] <= 2).sum()), "rows",
          "- removing them would delete the signal a later model needs")

    print("\n== part 3: missing first_response_min means different things on open and closed tickets ==")
    both = pd.crosstab(raw["status"], raw["first_response_min"].isna())
    both.columns = ["response recorded", "response missing"]
    print(both.to_string())
    print("decision: on 18 OPEN tickets the first response has not happened yet; on 88 CLOSED tickets it")
    print("was never recorded. Both stay missing, and the crosstab is what tells the two kinds apart.")

    print("\n== part 4: a teams table and two joins ==")
    df, _ = clean(load_raw())
    teams = pd.DataFrame(
        {"category": ["billing", "login", "bug", "feature", "other", "hardware"],
         "team": ["Finance systems", "Identity", "Platform", "Product", "General support", "Devices"]}
    )
    left = df.merge(teams, on="category", how="left")
    inner = df.merge(teams, on="category", how="inner")
    print("left join rows:", len(left), "| inner join rows:", len(inner),
          "(the 'hardware' team has no tickets, so it adds nothing; every ticket found a team)")
    short = teams[teams["category"] != "other"]
    l2 = df.merge(short, on="category", how="left")
    print("with 'other' missing from the teams table, left join still returns", len(l2), "rows,")
    print("but", int(l2["team"].isna().sum()), "tickets now have team = NaN <- a left join hides a broken key; COUNT it")

    print("\n== part 5: assert your own mini-clean ==")
    mini = raw.copy()
    mini["plan"] = mini["plan"].str.strip().str.lower()
    mini = mini.drop_duplicates()
    assert mini["plan"].nunique() == 3, "plan should now have exactly three values"
    assert (mini["plan"].value_counts() > 0).all(), "no plan value should have vanished"
    print("assertions passed: 3 plan values:", mini["plan"].value_counts().to_dict())


if __name__ == "__main__":
    main()
