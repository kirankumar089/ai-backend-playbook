"""
Module 3, lesson pandas-basics - the index, alignment by label, and Copy-on-Write.

    python pandas_basics_index.py       (run from examples/m03)

Three things that surprise people who come from SQL or Java collections:
  1. a Series is a labelled list: operations line up by LABEL, not by position;
  2. .loc[] takes labels, .iloc[] takes positions, and they agree only while the
     index is 0..n-1 in order;
  3. in pandas 3 every indexing result behaves as a copy (Copy-on-Write), so
     chained assignment df[mask]["col"] = x no longer changes anything.
"""
import warnings

import pandas as pd


def main():
    print("== a Series is a labelled list ==")
    free = pd.Series([1080, 673, 247], index=["free", "pro", "enterprise"], name="tickets")
    pro = pd.Series([300.0, 90.0, 20.0], index=["free", "pro", "enterprise"], name="response_min")
    print(free.to_string())
    print("free['pro'] =", free["pro"], "| free.loc['pro'] =", free.loc["pro"], "| free.iloc[1] =", free.iloc[1])

    print("\n== arithmetic lines up by LABEL, not by position ==")
    a = pd.Series([1, 2, 3], index=["mon", "tue", "wed"])
    b = pd.Series([10, 20, 30], index=["tue", "wed", "thu"])
    print("a:", a.to_dict())
    print("b:", b.to_dict())
    print("a + b (union of labels; a label in only one series is NaN):")
    print((a + b).to_string())

    print("\n== the same trap with DataFrames: filtered frames keep their labels ==")
    df = pd.DataFrame({"channel": ["email", "chat", "phone", "email"], "minutes": [240.0, 90.0, 20.0, 60.0]})
    subset = df[df["channel"] == "email"]
    print("subset (labels kept, positions renumbered):")
    print(subset.to_string())
    try:
        print("subset.iloc[0, 1] (first ROW by POSITION) ->", subset.iloc[0, 1])
        print("subset.loc[1, 'minutes'] (label 1)       ->", end=" ")
        print(subset.loc[1, "minutes"])
    except KeyError as e:
        print("KeyError:", e, "<- row label 1 is not in this subset's index (it was a chat row)")

    print("\n== Copy-on-Write: chained assignment no longer works ==")
    d = pd.DataFrame({"minutes": [240.0, -5.0, 90.0, 20.0], "flag": [False, False, False, False]})
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        d[d["minutes"] < 0]["flag"] = True          # what old tutorials do
    print("warning:", caught[0].category.__name__)
    print("first line of the warning:")
    print("   ", str(caught[0].message).splitlines()[0])
    print("d['flag'] after chained assignment:", d["flag"].tolist(), "<- UNCHANGED, with a warning")
    d.loc[d["minutes"] < 0, "flag"] = True          # the way that works
    print("d['flag'] after d.loc[mask, 'flag'] = True:", d["flag"].tolist())

    print("\n== reset_index: turning labels back into a column, and renumbering ==")
    print(subset.reset_index(drop=True).to_string())


if __name__ == "__main__":
    main()
